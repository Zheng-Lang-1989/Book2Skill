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

## 接口概要

- `POST /api/v1/upload`（form-data: `files`，query: `user_id?`）
- `POST /api/v1/parse`（json: `{ file_id, user_id? }`）
- `POST /api/v1/convert`（json: `{ parse_file_path, file_id, user_id?, custom_params? }`）
- `GET /api/v1/progress?file_id=...`
- `GET /api/v1/history`（query: `user_id? status? format? keyword? page page_size`）
- `GET /api/v1/download?token=...`（或兼容 `skill_file_path=...`）
- `POST /api/v1/batch/convert`
- `GET /api/v1/batch/download?skill_file_paths=...&skill_file_paths=...`

