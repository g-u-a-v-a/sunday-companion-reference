# Sunday Companion Reference

給 [Sunday](https://github.com/g-u-a-v-a/Sunday) 的設計參考專案：把桌寵社群（DSH「大肥魚」一類插件）驗證過的四個設計，用原創的 Python 實作寫成可測試的小模組，供 Sunday 之後用 C# 重寫統合時對照。

這不是 Sunday 本體，也不是任何第三方專案的複製品。程式碼全部原創，只借鑑設計概念。

## 四個模組

| 模組 | 設計 | 安全邊界 |
|---|---|---|
| `companion/clock.py` 生物鐘 | 安靜時段、最小間隔、每日次數與 token 預算，決定何時可主動行動 | 上限都是硬上限，跨日自動重置 |
| `companion/diary.py` 日記記憶 | append-only 事件日誌、每日摘要、重要事實分開存 | 只追加不修改，可稽核；上下文只讀摘要省 token |
| `companion/gate.py` 發言閘門 | 對外訊息先進佇列，批准才送出 | 預設全批准制；放寬後仍有每日上限與關鍵字攔截 |
| `companion/speakup.py` 主動搭話 | 生物鐘 → 組上下文（人設＋記憶）→ 模型產生一句話 → 過閘門 → 寫回日記 | 模型以 callable 注入，方便接 LM Studio 或假模型測試 |

## 為什麼需要閘門

2026 年 B 站「魚災」是前車之鑑：大量 AI 桌寵帳號集體自動留言，淹沒留言區也害帳號被封。主動搭話和對外發言必須有安靜時段、頻率上限、預算上限與批准流程，預設全部關閉或需批准，放寬是使用者的明確選擇。

## 執行測試

```bash
python3 -m unittest discover -s tests -v
```

不需要任何第三方套件，Python 3.10 以上即可。

## 統合進 Sunday 的對照

見 [docs/sunday-integration.md](docs/sunday-integration.md)：每個模組對應 Sunday 哪個部分、C# 重寫時要注意什麼、建議的實作順序。

## 授權

MIT。隨意參考、重寫、統合。
