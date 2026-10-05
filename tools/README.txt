圖集處理工具（Python 3 + numpy + scipy + Pillow）
1. 將使用者的圖集 jpeg 放在 /home/claude/atlas/（檔名見原圖集）
2. python3 extract.py   → 去除假棋盤格背景、切出每個角色/道具（cut/*.png）
3. python3 export.py    → 輸出遊戲用 2x 超取樣 PNG 到 assets/，並補上普通熊的眼鏡
4. python3 export_bg.py → 輸出平台磚、遠景天際線、城市剪影、黃昏天空、glow
遊戲啟動時由 js/art.js 的 preloadArt() 載入 assets/；任何檔案缺漏會自動退回程式繪製的貼圖。
