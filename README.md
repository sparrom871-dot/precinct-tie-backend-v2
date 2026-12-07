# 投開票所同票分析

上傳一場選舉的投開票所得票資料，選兩位候選人，檢查 **0 票差的出現次數相對附近票差是否偏高**。

## 組員與連結


- 姓名：張耀騰
- GitHub：[sparrom871-dot](https://github.com/sparrom871-dot)
- [後端 repo](https://github.com/sparrom871-dot/precinct-tie-backend-v2) · [前端 repo](https://github.com/sparrom871-dot/precinct-tie-frontend)
- [後端 Docker Hub](https://hub.docker.com/r/sparrom871/precinct-tie-backend-v2) · [前端 Docker Hub](https://hub.docker.com/r/sparrom871/precinct-tie-frontend)

這個工具可以幫助查核人員或關注開票結果的讀者，檢視同票所數相對於鄰近票差是否偏高。使用者可以據此決定是否進一步核對原始開票紀錄。

## 啟動與展示

啟動 Docker Desktop，在 WSL Ubuntu 24.04 的 Bash 進入後端 repo。Compose 會從 GitHub 建置前端 v0.1.2。前端使用 8501，後端 Swagger 使用 8000。

```bash
docker compose up --build
# 在第二個 Bash 終端機進入同一目錄，再執行 docker compose ps
```

1. 開啟 [Streamlit](http://localhost:8501)，上傳另附的 `taoyuan-mayor-115.csv`。也可以先用專案內的 `examples/synthetic.csv`。
2. 選擇兩位候選人後按「執行同票檢定」。看 −100 到 +100 票的分布圖、0 票差所數、附近每格平均所數與單尾 p 值。切換「全距」可查看所有票差。
3. 打開「檢視同票明細」，再換成 [`examples/invalid.csv`](examples/invalid.csv)。第二行把候選人甲的票數填成 `-1`，上傳時應立即看到 HTTP 422 和「第 2 行得票數須為非負整數（最多 7 位數）」。用 [`test_bad_upload`](tests/integration/test_api.py#L29) 說明測試如何檢查候選人查詢和 `POST /predict` 的拒絕結果。實際得零票時填 `0`，缺值會被拒絕。
4. 從 [FastAPI 文件](http://127.0.0.1:8000/docs) 介紹 `/candidates`、`/predict` 及 `/health`。

結束時，在此目錄執行 `docker compose down`。

若要一起測試前端 repo 中尚未發布的修改，將兩個 repo 放在同一層，在後端根目錄執行：

```bash
FRONTEND_CONTEXT=../precinct-tie-frontend docker compose up --build
```

想與另一個使用 8501 的專案同時執行時，可加上 `FRONTEND_PORT=8502` 並開啟 `http://localhost:8502`。

## 輸入格式

上傳 UTF-8 CSV，每列是單一投開票所的一位候選人票數。檔案應只包含一場選舉。各所應列出相同候選人，包括 0 票。投開票所用 `district` 與 `precinct` 的組合識別。票數須為非負整數，重複或缺值會被拒絕。

```csv
district,precinct,candidate,votes
甲區,001,候選人甲,12
甲區,001,候選人乙,12
```

桃園市資料從使用者提供的 `all.zip` 中，取 `縣表3-1-68000(桃園市)-115年桃園市縣市長選舉候選人在各投開票所得票數一覽表.xls`。轉換時逐所核對候選人總票數與有效票數。其餘縣市可各自轉成一份 CSV，每次上傳一個縣市。真實資料存於本機，repo 裡存放合成測試檔。[中選會 115 年選舉計票資訊](https://vote.cec.gov.tw/home/zh-TW/)

如需從原始壓縮檔重做轉換，請在虛擬環境安裝 `xlrd==2.0.2`，再執行下列指令。轉換工具限定這種縣市長工作表格式，輸出路徑須尚不存在。

```bash
python tools/convert_cec.py '/mnt/c/path/to/all.zip' 桃園市 '/mnt/c/path/to/taoyuan-mayor-115.csv'
```

資料授權參考中選會刊載的政府資料開放授權條款第 1 版。該宣告要求註明出處，適用範圍及例外以中選會公告為準。[中選會網站資料開放宣言](https://web.cec.gov.tw/central/article/21322)

## 檢定方法

定義每所的有號票差為 A 得票減 B 得票。排除兩人都得 0 票的所，將它們另列。0 票差附近的比較集合固定為 ±2、±4、±6、±8、±10。兩人的合計票數為奇數時，只可能產生奇數票差，因此奇數票差仍畫在圖上，但無法貢獻檢定統計量。

觀察統計量為 **0 票差所數減去十個比較格的平均所數**。同一行政區內，固定兩位候選人的各自總票數，也固定每所兩人的合計票數。依序以超幾何分布抽樣，在這些固定條件下模擬區內可交換的選票分配。統計量為 0.1 所的倍數，使用整數縮放比較，避免浮點誤差影響尾端計數。

預設固定種子 20261206，模擬 10,000 次。單尾 p 值為（模擬統計量大於或等於實際值的次數 + 1）除以（模擬次數 + 1）。以 0.05 為門檻。API 與 CLI 的 `right_tail_reference` 提供模擬統計量的第 95 百分位，供右尾判斷參考。統計量是離散的，在參考值上或附近時，是否顯著仍以右尾 p 值為準。先用一組已指定的候選人做檢定。若先搜尋許多組合才挑案例，個別 p 值適合當探索結果。行政區內的支持度差異可能使交換性假設不適用。開票疑義需核對原始紀錄。[隨機化檢定的 p 值算法](https://arxiv.org/abs/1603.05766)

## 輸出欄位（Output）

CLI 與 `POST /predict` 使用相同分析函式，回傳相同結構的 JSON。

| 欄位 | 型態 | 說明 |
| --- | --- | --- |
| `candidate_a` | string | 候選人 A |
| `candidate_b` | string | 候選人 B |
| `total_precincts` | integer | CSV 中的投開票所總數 |
| `analyzed_precincts` | integer | 排除兩人皆為零票後的投開票所數 |
| `ties` | array | 同票明細，每筆包含 `district`、`precinct`、`a`、`b` |
| `zero_zero` | array | 兩人皆為零票的明細，另列且不納入檢定 |
| `tie_rate` | number | 同票所數除以納入分析所數（0 至 1） |
| `histogram` | array | 各實際有號票差的所數，每筆含 `difference`、`count` |
| `neighbors` | array | 十個偶數比較格的所數，每筆含 `difference`、`count` |
| `neighbor_mean` | number | 十個比較格的平均所數 |
| `local_excess` | number | 同票所數減去附近每格平均所數，即觀察統計量 |
| `p_value` | number | 右尾 Monte Carlo p 值，含加一修正 |
| `right_tail_reference` | number | 模擬統計量的第 95 百分位（所） |
| `reference_interval` | array | 保留的中央 95% 模擬基準範圍（第 2.5、97.5 百分位） |
| `simulations` | integer | 模擬次數 |
| `seed` | integer | 亂數種子 |
| `exceedances` | integer | 模擬統計量大於等於觀察統計量的次數 |
| `simulation_histogram` | array | 模擬統計量次數分布，每筆含 `excess`、`count` |

## 合成資料的預期執行結果

安裝套件後，於後端 repo 根目錄執行：

```bash
precinct-ties examples/synthetic.csv --a 候選人甲 --b 候選人乙
```

以下是沿用同一分析程式與資料時的預期數值，來自舊後端 v0.1.3 的 [正式發布 CI 日誌](https://github.com/sparrom871-dot/precinct-tie-backend/actions/runs/47649092348)，使用內建合成資料與預設參數，並非真實選舉結果。

| 指標 | 預期結果 |
| --- | ---: |
| 投開票所總數 | 6 |
| 納入分析所數 | 5 |
| 同票所數 | 2 |
| 兩人皆為零票所數 | 1 |
| 同票比例 | 40% |
| 附近每格平均所數 | 0.1 |
| 觀察統計量 | 1.9 |
| 模擬次數 | 10,000 |
| 亂數種子 | 20261206 |
| 模擬統計量達到或超過觀察值的次數 | 599 |
| 右尾 p 值 | 0.059994000599940006 |
| 模擬第 95 百分位 | 1.9 |
| 中央 95% 模擬基準範圍（僅保留於 JSON） | [-0.4, 1.9] |

在 5% 顯著水準下不拒絕虛無假設；即使觀察統計量等於第 95 百分位，仍以右尾 p 值判定。

## 建置來源

本專案以課程 Cookiecutter Template 建立新架構，移植[原後端](https://github.com/sparrom871-dot/precinct-tie-backend/tree/5ceca074f7bb969b3bab869833f6181157f6a9e8)的既有統計演算法、CLI、API 和合成資料，並沿用前端 v0.1.2。CSV 處理入口另外支援路徑及檔案物件，以符合課程規範；統計計算與輸出結構不變。Template 版本：[`13120a294e5b724956d57eecd7df2bdbe32f9c8a`](https://github.com/drweihungpan-lab/devops-python-package-template/tree/13120a294e5b724956d57eecd7df2bdbe32f9c8a)。未將真實選舉資料或憑證放入公開 repo。舊版 CI/PR/Release 只是歷史資料，不代表本專案已通過驗證。

## 本機安裝與測試

```bash
python3.12 -m venv .venv
source .venv/bin/activate
which python
python --version
python -m pip install -r requirements.txt
make install-dev
make test-pytest
precinct-ties examples/synthetic.csv --a 候選人甲 --b 候選人乙
```

`make help` 顯示快捷指令。`tests/unit` 驗證統計行為及不合法輸入；`tests/integration` 驗證 CLI/API 與處理函式的一致性。`setup.cfg` 管理版本、依賴與 CLI entry point；`requirements.txt` 固定直接執行依賴及 Starlette/AnyIO 相容版本，並非完整鎖定檔。FastAPI、Uvicorn、python-multipart 是正式依賴，httpx 與 pytest 只在 test extra。依 Session 4，Dockerfile 的 ENTRYPOINT 是 CLI；Compose 用 entrypoint 覆寫為 Uvicorn，兩者共用同一映像。`make install-test` 使用非 editable 安裝；`make docker-test` 建置並測試本機映像。可用 `uvicorn precinct_ties.api:app --port 8000` 直接測試 API（與 Compose 擇一，避免 port 衝突）。

## 正式發布與 3R 驗證

目標版本：後端 v0.1.0 / Docker Hub `sparrom871/precinct-tie-backend-v2:0.1.0`，前端 v0.1.2。發布完成後於乾淨 clone 執行：

```bash
git switch --detach v0.1.0
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make install-test
make test-pytest
docker pull sparrom871/precinct-tie-backend-v2:0.1.0
docker run --rm -v "$PWD/examples:/data:ro" sparrom871/precinct-tie-backend-v2:0.1.0 /data/synthetic.csv --a 候選人甲 --b 候選人乙
bash tools/compare-release.sh
```

同一正式映像也可獨立啟動 API（先停止 Compose 以免 port 衝突）：

```bash
docker run --rm -p 127.0.0.1:8000:8000 --entrypoint uvicorn sparrom871/precinct-tie-backend-v2:0.1.0 precinct_ties.api:app --host 0.0.0.0 --port 8000
```

在瀏覽器開啟 `/docs`，測試 GET /health、POST /predict（multipart 欄位 `file`，另有 a、b），以及錯誤 CSV 的 HTTP 422。

比對工具記錄 git SHA、CSV SHA-256、Python 版本、pip freeze、Docker 版本、映像 digest、指令及完整 JSON。它檢查映像的 commit label 與本機 HEAD 一致，兩次本機 CLI 和 Docker CLI 逐位元組比對；API JSON 正規化物件鍵順序及排版後逐位元組比對。所有欄位、值、型別、陣列順序及衍生小數均須一致，不刪除欄位、不四捨五入、不把缺值視為零。單元測試僅對衍生小數使用 `pytest.approx`，離散資料精確比較。輸出位於 `results/comparison-*`，正式發布 CI 亦會保存 artifact。

## 展示證據

正式展示版本：Backend v0.1.0、Frontend v0.1.2。

Backend commit SHA：`eca32a0a3f41d9c6400884f4dc326bf7072213fb`

| 驗證項目 | 結果 |
| --- | --- |
| pytest | 8 passed |
| Docker CLI | PASS |
| Docker Compose | PASS |
| Docker Hub Release | PASS |
| Repeatability | PASS |
| Replicability：CLI | PASS |
| Replicability：API | PASS |

- [正式 Release v0.1.0](https://github.com/sparrom871-dot/precinct-tie-backend-v2/releases/tag/v0.1.0)
- [Tests and Compose](https://github.com/sparrom871-dot/precinct-tie-backend-v2/actions/runs/47898617643)
- [Docker 發布與 3R 驗證](https://github.com/sparrom871-dot/precinct-tie-backend-v2/actions/runs/47898617419)
- [完整比較紀錄](https://github.com/sparrom871-dot/precinct-tie-backend-v2/actions/runs/47898617419/artifacts/16095572226)
- [本人建立的 PR #1](https://github.com/sparrom871-dot/precinct-tie-backend-v2/pull/1)
- [前端 Release v0.1.2](https://github.com/sparrom871-dot/precinct-tie-frontend/releases/tag/v0.1.2)
- [個人反思](REFLECTION.md)
