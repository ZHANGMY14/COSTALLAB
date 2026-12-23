import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
from scipy.ndimage import gaussian_filter

G = 9.81

def dispersion_k(omega, h):
    # Newton iteration for omega^2 = g k tanh(kh)
    k = max(omega**2 / G, 1e-6)
    for _ in range(60):
        kh = k*h
        f = G*k*np.tanh(kh) - omega**2
        df = G*(np.tanh(kh) + kh/(np.cosh(np.clip(kh, -50, 50))**2))
        knew = k - f/max(df, 1e-12)
        if abs(knew-k) < 1e-11:
            break
        k = max(knew, 1e-8)
    return k

def run_simulation(p):
    nx, ny = p["nx"], p["ny"]
    Lx, Ly = p["length_x"], p["length_y"]
    x = np.linspace(0, Lx, nx); y = np.linspace(0, Ly, ny)
    dx, dy = x[1]-x[0], y[1]-y[0]
    X, Y = np.meshgrid(x, y)
    omega = 2*np.pi/p["period"]
    k = dispersion_k(omega, p["depth"])
    theta = np.deg2rad(p["direction_deg"])
    kx, ky = k*np.cos(theta), k*np.sin(theta)

    # Helmholtz equation: (nabla^2 + k^2) eta = 0.
    # A damped outer sponge layer suppresses artificial boundary reflections.
    n = nx*ny
    A = lil_matrix((n, n), dtype=np.complex128)
    b = np.zeros(n, dtype=np.complex128)
    def idx(j, i): return j*nx+i

    sponge = np.zeros((ny, nx))
    sx = max(4, int(0.12*nx)); sy = max(4, int(0.12*ny))
    for i in range(nx):
        if i < sx: sponge[:, i] += ((sx-i)/sx)**2
        if i >= nx-sx: sponge[:, i] += ((i-(nx-sx-1))/sx)**2
    for j in range(ny):
        if j < sy: sponge[j, :] += ((sy-j)/sy)**2
        if j >= ny-sy: sponge[j, :] += ((j-(ny-sy-1))/sy)**2

    obstacle = np.zeros((ny, nx), dtype=bool)
    if p["breakwater"]:
        obstacle = ((np.abs(X-p["bw_x"]) <= p["bw_length"]/2) &
                    (np.abs(Y-p["bw_y"]) <= p["bw_width"]/2))

    c0 = 1/dx**2; c1 = 1/dy**2
    for j in range(ny):
        for i in range(nx):
            q = idx(j, i)
            if obstacle[j, i]:
                # Approximate rigid obstacle as a low-amplitude interior mask.
                A[q, q] = 1.0
                b[q] = 0.0
                continue
            # Complex damping term creates an absorbing sponge at outer boundaries.
            diag = -2*c0 - 2*c1 + k**2 + 1j*(0.45*k**2)*sponge[j, i]
            A[q, q] = diag
            if i > 0 and not obstacle[j, i-1]: A[q, idx(j, i-1)] = c0
            if i < nx-1 and not obstacle[j, i+1]: A[q, idx(j, i+1)] = c0
            if j > 0 and not obstacle[j-1, i]: A[q, idx(j-1, i)] = c1
            if j < ny-1 and not obstacle[j+1, i]: A[q, idx(j+1, i)] = c1
            # Incoming plane wave imposed through a soft source strip near x=0.
            if i == 1:
                target = np.exp(1j*(kx*X[j, i] + ky*Y[j, i]))
                strength = 2.0*c0
                A[q, q] += strength
                b[q] += strength*target

    phi = spsolve(A.tocsr(), b).reshape(ny, nx)
    amp = np.abs(phi)
    # Scale the incoming field to the requested incident wave height.
    H = p["wave_height"] * amp / max(np.mean(amp[:, max(2, int(0.08*nx)):max(4, int(0.18*nx))]), 1e-10)
    H[obstacle] = np.nan

    # Illustrative morphodynamic proxy: wave-energy gradients drive a smoothed
    # divergence-like bed response. Not a sediment transport closure.
    energy = (H**2)
    safe = np.nan_to_num(energy, nan=0.0)
    grad_y, grad_x = np.gradient(safe, dy, dx)
    proxy = gaussian_filter(-(np.gradient(grad_x, dx, axis=1) +
                              np.gradient(grad_y, dy, axis=0)), sigma=1.2)
    proxy /= max(np.nanmax(np.abs(proxy)), 1e-12)
    hours = p["morph_hours"]
    dz = p["mobility"] * hours * 0.002 * proxy
    dz[obstacle] = np.nan

    residual = np.linalg.norm(A.tocsr() @ phi.ravel() - b) / max(np.linalg.norm(b), 1e-12)
    rows = ["x_m,y_m,wave_height_m,bed_change_m"]
    for j in range(ny):
        for i in range(nx):
            if np.isfinite(H[j, i]):
                rows.append(f"{X[j,i]:.6f},{Y[j,i]:.6f},{H[j,i]:.8f},{dz[j,i]:.8f}")
    return {"X": X, "Y": Y, "H": H, "dz": dz, "residual": float(residual),
            "csv": "\n".join(rows)}
