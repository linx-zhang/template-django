# template-django

## 本地启动

需要 Python 3、uv、Make 和 Docker Compose v2。所有 `make` 命令从仓库根目录执行。

```sh
make setup
make dev
```

`make setup` 首次从 `.env.example` 生成本地 `.env` 和随机密钥，启动 PostgreSQL，在 `backend/.venv` 安装锁定依赖并迁移。重复执行不会替换已有配置。请保留与本地数据库卷对应的 `.env`，已有数据库不会因修改环境变量而更新密码。

- `make dev PORT=8090` 临时覆盖 Web 端口。`/health/live` 检查进程，`/health/ready` 检查数据库。
- `make check` 执行 Ruff、迁移一致性检查和 pytest。只对本地开发库或 CI 测试库运行。
- `make worker` 在另一个终端启动 Redis 和任务消费者。默认 Web 和测试不需要 Redis。
- 先用 Ctrl+C 停止本地开发进程，再用 `make down` 移除本项目的容器和网络，保留数据库卷。

默认访问 [Admin](http://127.0.0.1:8050/admin/)。本地 PostgreSQL 端口 15433，Redis 端口 16380。没有预设管理员，在根目录执行 `uv run --directory backend python manage.py createsuperuser` 交互创建。

## 后端边界

- `backend/config/` 负责设置、路由、健康检查和 WSGI/ASGI。`manage.py` 默认开发配置；部署入口默认生产配置，需要独立的 `DJANGO_SECRET_KEY`、`DJANGO_ALLOWED_HOSTS` 和数据库环境变量。部署时收集静态文件，由代理或静态资源服务提供 `/static/`。
- `backend/apps/accounts/` 是自定义用户模型与 Admin 的基础，不是临时示例。已有迁移后不要随意替换用户模型。按业务新增 `apps/<feature>/`，需要外部 API 时再加 DRF。
- 模型变更后在 `backend/` 执行 `uv run python manage.py makemigrations`，审阅迁移后回到根目录执行 `make migrate`。
- `backend/config/celery.py` 自动发现应用的 `tasks.py`，内置 `ping` 探针。依赖写入结果的任务通过 `delay_on_commit()` 派发。需要周期任务时另开终端运行 `make beat`，同一套计划只启动一个调度器。默认无周期任务、无结果存储。

## 作为产品仓库使用

1. 用此模板创建产品仓库，修改 `backend/pyproject.toml` 的项目名，在 `backend/` 执行 `uv lock`，更新 README 和 `AGENT.md`。迁移、依赖和测试随代码一起维护。
2. 需要 React + TypeScript 时，将前端母版的应用源码、配置和锁文件放入同仓库的 `frontend/`，不复制 `.git`、依赖目录、密钥或覆盖根配置。前端保留自己的包管理器、测试和构建产物。开发时代理 `/api`，上线可由网关同域分流。接口变更和调用端在同一 PR 验证。
3. 普通业务先放后端模块，异步工作先放 worker。只有需要独立依赖、扩缩容或故障隔离的服务才放 `services/<name>/`。同仓库不要求同进程、同镜像或同时发布。

Compose 只提供本地基础设施。`.github/workflows/backend.yml` 执行后端检查，不负责部署。
