# CoastalLab v0.1 — 本地数值模拟原型

这是一个可在本地启动的科研软件原型，提供二维频域波场求解、离岸堤参数设置、波高可视化和简化床面响应示例。

## 重要的模型边界
当前内核求解的是**常系数二维 Helmholtz 近似模型**，并用阻尼海绵层降低外边界反射；离岸堤以简化内部障碍掩膜表示。床面变化是波能梯度驱动的参数化演示量。

它**不是**经过验证的 DRBEM，也没有调用 Delft3D。不能把当前床面变化当作真实泥沙输运预测或工程设计结果。后续版本应分别实现并验证 DRBEM/MMSE 求解器、Delft3D-FM 文件接口与守恒网格映射，再开展双向耦合。

## 启动（macOS / Linux）
建议 Python 3.10–3.12：

```bash
cd coastallab_v1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

浏览器通常会自动打开 `http://localhost:8501`。

## Windows
```powershell
cd coastallab_v1
py -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

## v0.1 功能
- 网格规模、计算域、水深、波高、周期和波向控制
- 离岸堤开关与几何参数控制
- 稀疏复数线性系统求解
- 波高场和床面响应图
- CSV 结果导出

## 下一阶段建议
1. 用规则波解析解和已发表基准算例验证当前求解器。
2. 用 DRBEM 求解改进缓坡方程，显式处理结构物边界条件。
3. 增加 Delft3D-FM 输入输出适配器和网格映射。
4. 将波浪辐射应力、近底轨道速度等变量以守恒方式传递，并验证质量/动量守恒。
