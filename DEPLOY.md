# HealthOrbit 部署指南

## 一、后端部署（Python FastAPI）

### 1. 创建独立 conda 环境

```bash
conda create --name kevin-healthorbit-backend python=3.11
```

### 2. 激活环境

```bash
conda activate kevin-healthorbit-backend
```

> **切勿在 base 环境安装任何东西**，始终先激活自己的 conda 环境。

### 3. 进入后端目录并安装依赖

```bash
cd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/backend
pip install -r requirements.txt
```

### 4. 本地测试运行

```bash
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 9001
```

确认能正常启动后 `Ctrl+C` 停止。

### 5. 使用 pm2 部署

```bash
pm2 start "python3 -m uvicorn app.main:app --host 0.0.0.0 --port 9001" \
  --name "kevin-HealthOrbit-后端-9001" \
  --cwd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/backend
```

> **注意：** 服务器上使用 `python3` 而非 `python`。pm2 运行时需确保使用 conda 环境里的 python3。可以用 `which python3` 确认路径，如果 pm2 没有继承 conda 环境，改用绝对路径：
>
> ```bash
> # 先查看 conda 环境中 python3 路径
> which python3
> # 假设输出为 /root/miniconda3/envs/kevin-healthorbit-backend/bin/python3
> # 则用绝对路径启动：
> pm2 start "/root/miniconda3/envs/kevin-healthorbit-backend/bin/python3 -m uvicorn app.main:app --host 0.0.0.0 --port 9001" \
>   --name "kevin-HealthOrbit-后端-9001" \
>   --cwd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/backend
> ```

---

## 二、前端部署（Vue + Vite）

前端有两种方式，推荐方式 A（构建静态文件用 nginx 部署）：

### 方式 A：构建后用 nginx / 静态服务器

```bash
cd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/frontend
npm install
npm run build
```

构建产物在 `dist/` 目录，配合 nginx 或其他静态服务器部署即可。

### 方式 B：直接用 pm2 运行 dev server（开发环境快速部署）

```bash
cd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/frontend
npm install
pm2 start "npx vite --host 0.0.0.0 --port 9173" \
  --name "kevin-HealthOrbit-前端-9173" \
  --cwd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit/frontend
```

---

## 三、常用 pm2 管理命令

| 命令 | 说明 |
|------|------|
| `pm2 list` | 查看所有部署项目 |
| `pm2 logs <id>` | 查看指定服务日志 |
| `pm2 stop <id>` | 停止服务 |
| `pm2 restart <id>` | 重启服务 |
| `pm2 delete <id>` | 删除服务 |

---

## 四、关键提醒

1. **切勿在 base 环境安装任何东西**，始终先 `conda activate kevin-healthorbit-backend`
2. 后端的 `.env` 文件已配置好数据库连接等信息，部署到服务器时注意检查数据库地址 `10.10.0.102` 和 MinIO 地址 `10.10.31.191` 是否可达
3. 前端 `vite.config.ts` 里 proxy 已指向 `127.0.0.1:9001`（后端端口）
4. 后端端口 **9001**，前端端口 **9173**，命名时带上这些端口号方便识别
5. 服务器上使用 `python3` 命令，不是 `python`

---

## 五、代码更新与重启

### 只改了后端代码

```bash
# 1. 进入项目目录
cd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit

# 2. 拉取最新代码
git pull

# 3. 激活 conda 环境（如果有新增依赖才需要第4步）
conda activate kevin-healthorbit-backend

# 4. 有新依赖时才执行
pip install -r backend/requirements.txt

# 5. 重启后端
pm2 restart kevin-HealthOrbit-后端-9001
```

### 前后端都改了

```bash
# 1. 进入项目目录
cd /data/med-ai/med-AI-Brain/GroupFour/liuhaijun/healthorbit

# 2. 拉取最新代码
git pull

# 3. 后端 —— 激活环境 & 重启
conda activate kevin-healthorbit-backend
pip install -r backend/requirements.txt   # 有新依赖时执行
pm2 restart kevin-HealthOrbit-后端-9001

# 4. 前端 —— 重新构建（方式A：nginx 静态部署）
cd frontend
npm install                               # 有新依赖时执行
npm run build                             # 重新打包到 dist/，nginx 自动读取新文件

# 如果前端用的是方式B（pm2 dev server），则不需要 build，直接：
pm2 restart kevin-HealthOrbit-前端-9173
```

> **注意：**
> - 后端 `pm2 restart` 即可，pm2 会重新加载 Python 进程
> - 前端方式 A（nginx）：`npm run build` 后 nginx 自动读取新的 dist 文件，无需额外操作
> - 前端方式 B（pm2 dev server）：`pm2 restart` 即可
> - 如果本次更新修改了 `requirements.txt` 或 `package.json`，需要先安装依赖再重启

---

## 六、端口汇总

| 服务 | 端口 | 地址 |
|------|------|------|
| 后端 API | 9001 | http://localhost:9001 |
| API 文档 | 9001 | http://localhost:9001/docs |
| 前端应用 | 9173 | http://localhost:9173 |
