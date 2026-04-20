# 书籍转 Skill（Book2Skill）

基于 PRD 实现的「书籍文档 → 标准 Skill 文件」转换工具：

- 前端：Vue3 + Vite + Pinia + Axios + Element Plus
- 后端：FastAPI + SQLite（异步 SQLAlchemy）+ 文档解析（优先 opendataloader，失败则本地解析库兜底）

## 功能（对应 PRD）

- 上传：支持 PDF/EPUB，单文件 ≤ 100MB，单次最多 10 个文件
- 解析：生成解析后的 Markdown（`*_parse.md`）
- 转换：生成 `*_skill.md`，并按章节拆分为多个模块 md 文件（按需加载）
- 进度反馈：上传进度、解析/转换进度（轮询 `/api/v1/progress`）
- 取消：解析/转换中可取消
- 历史：支持按状态/格式筛选与关键字搜索；支持删除记录
- 下载：单文件下载（24 小时 token 链接）与批量 ZIP 下载

## 目录结构

- `backend/`：FastAPI 服务
- `frontend/`：Vue3 前端

## 本地启动

### 启动后端

在 `backend/` 下执行：

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

后端默认数据目录为 `backend/data/`（可在 `.env` 里通过 `DATA_DIR` 调整）。

### 启动前端

在 `frontend/` 下执行：

```bash
npm install
copy .env.example .env
npm run dev
```

然后访问 Vite 输出的本地地址（默认 `http://localhost:5173`）。

## Docker 部署（推荐）

在项目根目录执行：

```bash
docker compose up --build
```

### 配置镜像源（阿里云镜像加速）

如果你遇到拉取基础镜像失败（例如 `registry-1.docker.io ... EOF`），建议先把 Docker 的镜像源改为阿里云加速。

在 Windows（Docker Desktop）上：

1. 打开 Docker Desktop → **Settings** → **Docker Engine**
2. 在 JSON 中加入 `registry-mirrors`，示例：

```json
{
  "registry-mirrors": ["https://<你的阿里云加速器ID>.mirror.aliyuncs.com"]
}
```

3. 点击 **Apply & Restart** 重启 Docker
4. 验证：

```bash
docker pull python:3.11-slim
```

说明：

- 阿里云镜像加速地址需要在阿里云控制台开通后获取，形如 `https://<加速器ID>.mirror.aliyuncs.com`。
- 配置生效后再执行 `docker compose up --build`。

### 云服务器构建失败（pip / PyPI 网络问题）

如果云服务器上构建出现类似错误：

- `process "/bin/sh -c python -m pip install ... --upgrade pip" ... exit code: 2`

通常是构建机无法访问 PyPI（网络/代理/证书）导致。项目后端镜像已默认使用 **阿里云 PyPI 源**，并且不再强制 `pip --upgrade`。

如需自定义 PyPI 源（例如使用内网源），可以在构建时覆盖：

```bash
docker build -t book2skill-backend ./backend --build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ --build-arg PIP_TRUSTED_HOST=mirrors.aliyun.com
```

启动后：

- 前端地址：`http://localhost:5173`
- 后端地址：`http://localhost:8000`（健康检查：`/api/v1/healthz`）

数据持久化：

- 后端的 `DATA_DIR` 会映射到名为 `backend_data` 的 Docker volume（包含上传文件、解析产物与 SQLite 数据库）。

注意事项：

- 需要先启动 Docker Desktop（并确保 Linux engine 可用），否则会出现 “cannot find the file specified / dockerDesktopLinuxEngine” 之类的连接错误。
- `docker-compose.yml` 默认读取 `backend/.env` 作为后端环境变量来源；如需修改配置，可直接改 `backend/.env` 后重启容器。

## 接口概要

- `POST /api/v1/upload`（form-data: `files`，query: `user_id?`）
- `POST /api/v1/parse`（json: `{ file_id, user_id? }`）
- `POST /api/v1/convert`（json: `{ parse_file_path, file_id, user_id?, custom_params? }`）
- `GET /api/v1/progress?file_id=...`
- `GET /api/v1/history`（query: `user_id? status? format? keyword? page page_size`）
- `GET /api/v1/download?token=...`（或兼容 `skill_file_path=...`）
- `POST /api/v1/batch/convert`
- `GET /api/v1/batch/download?skill_file_paths=...&skill_file_paths=...`

