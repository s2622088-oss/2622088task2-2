# 気象庁 天気予報アプリ

気象庁の公開JSON APIから地域一覧と天気予報を取得し、選択した地域の予報をカード形式で表示するFletアプリです。

## 起動方法

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

起動時に地域一覧を取得し、最初の地域の予報を表示します。左の地域名を選ぶと、その地域の予報に切り替わります。

## 使用API

- 地域一覧: `https://www.jma.go.jp/bosai/common/const/area.json`
- 地域別予報: `https://www.jma.go.jp/bosai/forecast/data/forecast/{地域コード}.json`
- 天気アイコン: `https://www.jma.go.jp/bosai/forecast/img/{天気コード}.svg`

APIへのアクセスには `requests` を使用しています。地域リストには `offices` の予報区コードを使い、予報JSONの `weatherCodes` から対応するSVGアイコンを表示します。
