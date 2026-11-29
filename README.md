# 物流訂單與出貨資料驗證

**延伸作品** · [庫存管理與補貨提醒](inventory-tracker/)

使用 Python 與 SQLite 比對模擬訂單和出貨紀錄。SQL 依訂單編號彙總有效出貨量並執行檢查，Python 將異常清單匯出為 CSV。

**[查看線上展示](https://logistics-order-qa-portfolio.mythiclace5.chatgpt.site/)** · **[查看範例報告](output/findings.csv)**

## 範例結果

以 **8 筆訂單**和 **11 筆出貨紀錄**執行 6 項檢查，共找出 **6 筆異常**。以下為模擬資料的結果。

| 檢查項目 | 範例結果 |
| --- | --- |
| 出貨超量 | O1003 訂購 7 件，出貨 9 件 |
| 結案出貨不足 | O1006 訂購 9 件，確認出貨 4 件 |
| 取消後仍有出貨 | 已取消的訂單 O1004 仍有出貨紀錄 |
| 出貨單號重複 | S009 出現兩次 |
| 出貨數量無效 | S007 的出貨數量為 0 |
| 查無對應訂單 | S006 對應的訂單 O9999 不存在 |

同一筆訂單可以分批出貨。計算出貨總量時，先排除單號重複與數量小於或等於 0 的紀錄。

## 專案檔案

- [audit.py](audit.py) 讀取資料並輸出異常報告
- [audit.sql](audit.sql) 執行六項對帳檢查
- [data/](data/) 存放模擬訂單與出貨紀錄
- [test_audit.py](test_audit.py) 包含四個自動化測試案例

## 執行方式

需要 Python 3.10 以上。於專案根目錄執行：

```bash
python audit.py
python -m unittest -v
```

第一個指令會產生 `output/findings.csv`，第二個指令會執行四個測試，涵蓋範例異常、分批出貨、結案缺少出貨紀錄及重複單號。
