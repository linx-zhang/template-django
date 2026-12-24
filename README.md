# template-django

## 本地启动

需要 Python 3、uv、Make 和 Docker Compose v2。所有 `make` 命令从仓库根目录执行。

```sh
make setup
make dev
```

`make setup` 首次从 `.env.example` 生成本地 `.env` 和随机密钥，启动 PostgreSQL、PgBouncer 和 Redis，在 `.venv` 安装锁定依赖并迁移。重复执行不会替换已有配置。请保留与本地数据库卷对应的 `.env`，已有数据库不会因修改环境变量而更新密码。

- `make dev PORT=8090` 临时覆盖 Web 端口。`/health/live` 检查进程，`/health/ready` 检查数据库和缓存。
- `make check` 执行 Ruff、迁移一致性检查和 pytest。只对本地开发库或 CI 测试库运行。
- `make worker` 在另一个终端启动任务消费者。缓存和队列共用 Redis，分别使用 database 1 和 0。
- 先用 Ctrl+C 停止本地开发进程，再用 `make down` 移除本项目的容器和网络，保留数据库卷。

默认访问 [Admin](http://127.0.0.1:8050/admin/)。本地 PostgreSQL 端口 15433，PgBouncer 端口 16433，Redis 端口 16380。运行时经 PgBouncer；迁移和测试建库直连 PostgreSQL。没有预设管理员，在根目录执行 `uv run python manage.py createsuperuser` 交互创建。

## 应用结构

- `config/` 负责设置、路由、健康检查和 WSGI/ASGI。`manage.py` 默认开发配置；部署入口默认生产配置，需要独立的 `DJANGO_SECRET_KEY`、`DJANGO_ALLOWED_HOSTS` 和数据库环境变量。部署时收集静态文件，由代理或静态资源服务提供 `/static/`。
- `apps/accounts/` 是自定义用户模型与 Admin 的基础，不是临时示例。已有迁移后不要随意替换用户模型。按业务新增 `apps/<feature>/`，需要外部 API 时再加 DRF。
- `apps/core/` 提供时间戳和可选审计基类。`apps/notes/` 是可移除示例，演示软删除、`created_by` / `updated_by` 和 Admin 写入服务。默认查询看不到已删除笔记。
- 模型变更后执行 `uv run python manage.py makemigrations`，审阅迁移后执行 `make migrate`。
- 缓存使用 Django `RedisCache`。业务代码通过 `django.core.cache.cache` 读写，不要把 Redis 当唯一数据源。
- `config/celery.py` 自动发现应用的 `tasks.py`，内置 `ping` 探针。依赖写入结果的任务通过 `delay_on_commit()` 派发。需要周期任务时另开终端运行 `make beat`，同一套计划只启动一个调度器。默认无周期任务、无结果存储。

## 从模板创建应用

仓库根目录就是 Django 项目目录。修改 `pyproject.toml` 中的项目名，执行 `uv lock`，再按新应用的需要更新 README 和 `AGENTS.md`。用 `make setup` 初始化后运行 `make check` 验证。

Compose 只提供本地基础设施。`.github/workflows/ci.yml` 执行应用检查，不负责部署。
