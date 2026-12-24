# template-django

## 本地启动

需要 Python 3、uv、Make 和 Docker Compose v2。所有 `make` 命令从仓库根目录执行。

```sh
make setup
make dev
```

`make setup` 首次从 `.env.example` 生成本地 `.env` 和随机密钥，启动 PostgreSQL、PgBouncer、Redis 和本地 S3 服务，在 `.venv` 安装锁定依赖、迁移并创建私有桶。重复执行不会替换已有配置。已有 `.env` 需要自行补上新增变量。请保留与本地数据库卷对应的 `.env`，已有数据库不会因修改环境变量而更新密码。

- `make dev PORT=8090` 临时覆盖 Web 端口。`/health/live` 检查进程，`/health/ready` 检查数据库、缓存和对象存储。
- `make check` 执行 Ruff、迁移一致性检查和 pytest。只对本地开发库或 CI 测试库运行。
- `make worker` 在另一个终端启动任务消费者。缓存和队列共用 Redis，分别使用 database 1 和 0。
- 先用 Ctrl+C 停止本地开发进程，再用 `make down` 移除本项目的容器和网络，保留数据卷。

默认访问 [Admin](http://127.0.0.1:8050/admin/)。本地 PostgreSQL 端口 15433，PgBouncer 端口 16433，Redis 端口 16380，S3 API 端口 19200。运行时经 PgBouncer；迁移和测试建库直连 PostgreSQL。没有预设管理员，在根目录执行 `uv run python manage.py createsuperuser` 交互创建。

JSON API 使用 Django 会话和 CSRF。浏览器先 `GET /api/v1/auth/csrf`，之后写请求带上 `X-CSRFToken`。`CORS_ALLOWED_ORIGINS` 与 `CSRF_TRUSTED_ORIGINS` 只列出明确的前端来源。

## 应用结构

- `config/` 负责设置、路由、请求 ID、健康检查和 WSGI/ASGI。`manage.py` 默认开发配置；部署入口默认生产配置，需要独立的 `DJANGO_SECRET_KEY`、`DJANGO_ALLOWED_HOSTS` 和数据库环境变量。部署时收集静态文件，由代理或静态资源服务提供 `/static/`。
- `apps/accounts/` 是自定义用户模型与 Admin 的基础，不是临时示例。已有迁移后不要随意替换用户模型。`/api/v1/auth/` 提供 CSRF、登录、退出和当前用户。
- `apps/core/` 提供时间戳和可选审计基类。`apps/notes/` 是可移除示例，演示软删除、未删除行唯一的 `slug`、`created_by` / `updated_by` 和 Admin 写入服务。默认查询看不到已删除笔记。匿名访问 Admin 会跳到登录页。
- `apps/assets/` 用数据库记录对象元数据和配额。客户端先申请上传，再直传 S3，最后调用 complete。服务端用 HEAD 核对大小和类型后才把状态改为 `uploaded`。业务模块通过 `mark_attached` / `release_attachment` 挂接或释放文件；仍处于 `attached` 的对象不能直接删除。API 错误响应保留 HTTP 状态码，并返回 `code`、`message`、`request_id`。
- 模型变更后执行 `uv run python manage.py makemigrations`，审阅迁移后执行 `make migrate`。
- 调用外部 HTTP 服务时使用 `apps.core.http.get_http()`，不要在业务代码里临时创建客户端。超时由 `HTTP_TIMEOUT_SECONDS` 控制，默认 10 秒。超时和连不上分别对应 `OutboundTimeout`、`OutboundUnavailable`。
- 后台任务把业务行状态写成 `queued`、`running`、`succeeded` 或 `failed`，并用 `apps.core.jobs.is_active()` 判断是否仍在进行。服务端读取对象字节时使用 `apps.assets.s3.get_object_bytes()`。
- 缓存使用 Django `RedisCache`。业务代码通过 `django.core.cache.cache` 读写，不要把 Redis 当唯一数据源。
- `config/celery.py` 自动发现应用的 `tasks.py`，内置 `ping` 探针。存储清理任务默认每小时调度一次，需要 Beat 进程。依赖写入结果的任务通过 `delay_on_commit()` 派发。

官方 `minio/minio` 镜像目前无法拉取。本地 Compose 使用兼容 MinIO/S3 API 的 `pgsty/silo`。生产环境把 `S3_ENDPOINT_URL` 换成真实 S3 或自建兼容服务即可。

## 镜像

```sh
docker build -t template-django .
uv run python manage.py collectstatic --noinput
```

镜像以非 root 用户运行 Gunicorn。静态文件在部署时收集。数据库、缓存和对象存储由部署环境提供，不打进应用镜像。

## 从模板创建应用

仓库根目录就是 Django 项目目录。修改 `pyproject.toml` 中的项目名，执行 `uv lock`，再按新应用的需要更新 README 和 `AGENTS.md`。用 `make setup` 初始化后运行 `make check` 验证。

Compose 只提供本地基础设施。`.github/workflows/ci.yml` 执行应用检查，不负责部署。
