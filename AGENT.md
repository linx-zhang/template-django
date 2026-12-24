# template-django · Agent 工作约定

本文件适用于整个仓库。以下是目标架构，不代表功能已经实现。开工前核对现有代码、README 和依赖，只做当前任务要求的部分。每个阶段都要能独立启动、验证和交接。

## 提交红线

- **提交信息禁止带 AI 工具署名 trailer**。禁止 `Co-authored-by: Grok Build`、`Co-authored-by: Cursor`、`Co-authored-by: Claude` 及同类工具署名、生成声明或联名尾行。唯一作者为 `Linx <133340140+linx-zhang@users.noreply.github.com>`。
- 仅在用户要求时提交或推送。提交前检查 `git diff --cached`、`git var GIT_AUTHOR_IDENT` 和拟提交消息全文，关闭工具自动署名。身份不符时停止，不改全局 Git 配置。
- 有历史时，提交前执行 `git log -1 --pretty=%B` 查看上一条消息；空仓库首次提交跳过。提交后、推送前再执行一次，并用 `git log -1 --pretty='%an <%ae>'` 核对实际作者。发现异常立即停止推送。
- 2026-12-17 曾因署名问题重写两个仓库的历史。若问题已进入 `main`，追加提交无法清除旧消息。先报告，未经明确授权禁止改写历史；仅最新一条有误时，修复才考虑 amend 和 `git push --force-with-lease`。

## 架构边界

后端代码和 Python 工具链位于 `backend/`，下文后端路径均相对此目录。仓库根目录统一管理 `.env`、Compose 和 Make 命令。接入前端时使用同仓的 `frontend/`；独立服务按需放入 `services/<name>/`。接口变更需同时检查调用方。

采用模块化单体。Web、后台任务和定时调度复用同一代码库和镜像，按职责分进程运行。默认只需 Web 和 PostgreSQL，关闭任务功能时启动、迁移和普通请求都不依赖 Redis。

配置从环境变量读取，只提交无敏感值的 `.env.example`，不预置管理员口令。用 `uv` 管理 `pyproject.toml`、`uv.lock` 和项目内 `.venv`。

- **应用入口**：采用受支持的 Django LTS 版本，以 Django ORM 和 Admin 为核心，默认走同步请求链路。`config/` 负责项目组装、根路由和 WSGI/ASGI 入口。`config/settings/` 区分公共、开发、测试和生产配置。生产关闭 DEBUG。
- **业务应用**：`apps/<feature>/` 按业务划分。模型、迁移、Admin、测试归所属应用。模型负责数据约束和单对象行为，`QuerySet` 或 `selectors.py` 封装可复用查询，`services.py` 负责跨对象写入和 `transaction.atomic()` 事务。直接使用 ORM，不再包一层通用仓储。
- **用户与权限**：首次迁移前在 `apps/accounts/` 定义基于 `AbstractUser` 的最小用户模型并设置 `AUTH_USER_MODEL`，在该应用的首个迁移中创建它。其他应用通过 `settings.AUTH_USER_MODEL` 或 `get_user_model()` 引用用户。优先复用 Django 的认证、组和权限。
- **入口边界**：Admin、管理命令和任务共用业务用例。需要对外 API 时使用 Django REST Framework，模块内 `api/` 处理序列化、权限和路由，统一挂到 `/api/v1/`。关键写入显式调用服务，不靠 signals 串联业务流程，不在 GET 请求中修改数据。

## 后台任务

- 使用 **Celery + Redis**。`config/celery.py` 负责应用初始化和自动发现，各应用 `tasks.py` 负责参数转换和用例调用。Redis 作为 broker，结果存储按需启用。定时任务用 Celery Beat，同一套计划只运行一个调度实例。
- 通过 `transaction.on_commit()` 在事务提交成功后派发依赖数据的任务，只传主键等可序列化参数，worker 重新查询。缓存使用 Django Cache API，与队列分开配置。Web 进程和 `AppConfig.ready()` 不启动 worker 或定时器。
- 任务按可能重复执行设计，明确幂等条件、超时、有限重试和失败日志。必须保证投递的场景使用事务发件箱，不能假设数据库提交与 Redis 入队是原子的。

## 补全顺序与验收

1. **先跑通项目**：完成配置、用户模型、首次迁移、Admin、结构化日志、存活与就绪检查。确认从空库可迁移、可交互创建管理员并登录。CI 增加 `manage.py check` 和 `manage.py makemigrations --check --dry-run`。
2. **跑通一个完整用例**：用一个可整体移除的示例应用验证模型约束、权限、Admin 和事务。用 pytest + pytest-django 覆盖正常写入、越权拒绝和回滚。启用 REST API 时同步验证接口权限与错误响应。
3. **按需接入任务**：通过 Compose 可选配置启动 Redis、worker 和需要时的 Beat。验证回滚不派发、提交后真实消费和重复执行，再验证关闭任务后 Web 仍能独立运行。
4. **交付给下一个项目**：README 记录改名、配置、迁移、启动、测试和删除示例的步骤。CI 从干净环境执行 `uv sync --locked`、Ruff、真实 PostgreSQL 空库迁移和测试。只记录已验证的命令，交接时说明未验证项。

不默认引入具体业务、完整权限中心、微服务拆分或空目录占位。替换核心组件前先说明需求、替代方案和迁移影响，取得确认后同步更新本文件。
