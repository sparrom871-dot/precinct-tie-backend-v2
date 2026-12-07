# 個人反思

## 組員資訊

姓名：張耀騰

GitHub：sparrom871-dot

## 1. 個人貢獻

本專案為單人專案，以投開票所得票資料為分析對象，將統計分析方法封裝成 Python Package，並建立 CLI、FastAPI、Streamlit 前端、自動化測試及 Docker Compose 執行環境。

本人建立的 Pull Requests：

- [PR #1：建立統計分析、API、測試與 Docker Compose](https://github.com/sparrom871-dot/precinct-tie-backend-v2/pull/1)
- [PR #2：整理正式發布與驗證證據](https://github.com/sparrom871-dot/precinct-tie-backend-v2/pull/2)

## 2. 學習心得

### 新學習的工具與方法

過去主要使用統計程式進行資料分析，本課程讓我了解如何將分析程式轉換為可安裝、可測試及可重複使用的 Python Package。

透過 Git、GitHub、Feature Branch 與 Pull Request 管理程式修改，再透過 pytest 與 GitHub Actions 自動驗證程式是否正常執行。

此外，FastAPI 可以讓其他應用程式呼叫統計分析函式，Streamlit 則提供使用者操作介面。Docker 與 Docker Compose 能降低執行環境差異所造成的問題。

### 遇到的問題與解決方法

原本後端專案的目錄結構與課程 Cookiecutter Template 不一致，套件安裝與 Docker 執行方式也有所不同。

因此，我重新使用課程 Template 建立新版後端，移植原有統計分析程式，將 Unit Test 與 Integration Test 分開，並調整 Dockerfile 的 ENTRYPOINT，使同一個 Docker Image 可以執行 CLI 或透過 Docker Compose 啟動 API。

最後透過 pytest、GitHub Actions 與正式 Docker Image 驗證分析結果的一致性。

### 對 3R 的理解

- **Repeatability：**在相同條件下重複執行相同分析程式。例如固定 CSV、亂數種子與模擬次數，確認兩次本機執行結果完全一致。
- **Replicability：**在略有不同的執行條件下，確認相同分析流程的結果一致。例如比較本機 Python 環境與 Docker Release Image 的分析結果。
- **Reproducibility：**在明顯不同的條件下，例如由他人獨立實作相同統計方法，確認是否能得到一致的研究結果。本專案尚未進行獨立實作驗證。

## 3. 未來應用計畫

未來希望將本課程所學應用於研究中的 Gaussian Process 與 Bayesian Optimization 程式，降低統計模擬因程式版本、套件版本及執行環境不同而產生的問題。

| 步驟 | 預計時間 | 成功標準 |
| --- | --- | --- |
| 使用 Git 管理研究程式與套件依賴 | 2026 年 12 月 | 能辨識每次實驗使用的程式版本 |
| 建立統計函式與自動化測試 | 2027 年 1 月 | 核心函式及固定輸入測試通過 |
| 建立容器化執行環境並比較實驗結果 | 2027 年 2 月 | 本機與容器中的結果符合預先定義的一致性標準 |

透過上述步驟，希望未來能更有效地管理研究程式、追蹤實驗結果，並讓其他研究人員使用相同的分析流程。
