# MotoTest Diary Automation

面向 MotoTest 日记平台的 Python 自动化项目。API 使用 `requests`，UI 使用 Playwright，支持 YAML 数据驱动、`real / mock / hybrid` 路由、Allure 报告和 OpenAPI 操作覆盖率。

## 安装

```bash
cd /Users/afanfan/MotoTest/diary-test
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,ui]"
playwright install chromium
brew install allure
```

本机 `dev` 配置默认使用 Playwright 的 `chrome` channel；如使用 Playwright 自带 Chromium，执行上面的安装命令即可。

## 启动被测服务

```bash
cd /Users/afanfan/MotoTest
./run.sh
```

## 运行

```bash
# 接口流程、断言回归和契约同步校验，真实后端
pytest tests/api tests/test_assertions.py tests/test_contract_sync.py \
  --env dev --mode real --alluredir=reports/allure/api

# 接口流程、断言回归和契约同步校验，本地 responses Mock
pytest tests/api tests/test_assertions.py tests/test_contract_sync.py \
  --env dev --mode mock --alluredir=reports/allure/api

# 一个 Playwright UI 流程，真实后端
pytest tests/ui --env dev --mode real --alluredir=reports/allure/ui
```

也可以用脚本入口：

```bash
./ci/run_api_real.sh
./ci/run_api_mock.sh
./ci/run_ui.sh
```

脚本默认自动使用 `diary-test/.venv`，并通过 `DIARY_ENV=test` 或
`DIARY_BASE_URL=http://host:port` 覆盖环境和服务地址。

独立 Mock 服务同时提供日记页面和状态化 CRUD API：

```bash
./scripts/run_mock_server.sh --port 18080
pytest tests/ui --env dev --mode real --base-url http://127.0.0.1:18080
```

## 配置

`config/config.yaml` 提供公共配置，`config/env/*.yaml` 按 `--env` 覆盖。环境变量使用 `DIARY_` 前缀和双下划线嵌套，例如：

```bash
export DIARY_API__BASE_URL=http://127.0.0.1:8080
export DIARY_UI__HEADLESS=true
export DIARY_UI__EXECUTABLE_PATH="/path/to/chrome"
```

`DIARY_MODE` 或 `--mode` 控制 API 路由：

- `real`：全部请求访问真实后端。
- `mock`：全部 `/api/*` 请求由 `responses` 和状态化 Mock 引擎处理。
- `hybrid`：`/api/*` 走 Mock，其余请求走真实服务。

## 报告

- Allure 原始结果：`reports/allure/api/`、`reports/allure/ui/`
- Allure HTML 报告：执行 `./ci/generate_report.sh` 生成到 `reports/allure-report/`
- Playwright trace：`reports/ui/traces/`
- 失败截图和 HTML 快照：`reports/ui/screenshots/`、`reports/ui/pages/`
- OpenAPI 操作覆盖率：`reports/interface-coverage/openapi-operation-coverage.txt`（直观摘要）和 `.json`（机器读取）
- 框架自身 Python 覆盖率：`reports/framework-coverage/html/index.html`（不代表 Java 被测服务）
- Java 被测服务覆盖率：`target/jacoco-api-report/index.html`（JaCoCo）

生成并查看 HTML 报告：

```bash
./ci/generate_report.sh
allure open reports/allure-report
```

也可以直接在浏览器打开 `reports/allure-report/index.html`。

框架自身 Python 覆盖率需要单独运行：

```bash
./ci/framework-coverage/start_with_coverage.sh
./ci/framework-coverage/combine_and_diff_cover.sh
open reports/framework-coverage/html/index.html
```

Java 后端覆盖率在仓库根目录运行 `./run-api-coverage.sh`，完成后打开
`target/jacoco-api-report/index.html`。

## 目录约定

- `tests/api/**/*.cases.yaml` 只放接口案例描述。
- `testdata/` 只放账号、种子数据和附件。
- `contract/openapi.yaml` 是 Mock、响应模型和操作覆盖率的契约源。
- 旧 `diary-api-tests/` 已停止执行；新流水线只引用 `diary-test/`。
