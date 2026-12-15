"""JMA forecast viewer built with Flet."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"
WEATHER_ICON_URL = "https://www.jma.go.jp/bosai/forecast/img/{code}.svg"
TIMEOUT = 15

BG = "#F2F5F7"
NAVY = "#30208C"
SIDEBAR = "#647F8C"
INK = "#263746"
MUTED = "#718096"


def fetch_json(url: str) -> Any:
    response = requests.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def load_offices() -> list[dict[str, str]]:
    """Return forecast office regions from JMA's area.json."""
    data = fetch_json(AREA_URL)
    offices = data.get("offices", {})
    return [
        {"code": code, "name": item.get("name", code)}
        for code, item in offices.items()
    ]


def extract_forecasts(payload: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Flatten JMA time-series forecast data into display cards."""
    cards: list[dict[str, str]] = []
    for report in payload:
        for series in report.get("timeSeries", []):
            times = series.get("timeDefines", [])
            weather_area = next(
                (a for a in series.get("areas", []) if "weathers" in a), None
            )
            if not weather_area:
                continue
            area_name = weather_area.get("area", {}).get("name", "")
            weathers = weather_area.get("weathers", [])
            weather_codes = weather_area.get("weatherCodes", [])
            winds = weather_area.get("winds", [])
            waves = weather_area.get("waves", [])
            temps = weather_area.get("temps", [])
            for index, raw_time in enumerate(times):
                try:
                    date = datetime.fromisoformat(raw_time.replace("Z", "+00:00"))
                    date_label = f"{date.month:02}/{date.day:02}"
                except ValueError:
                    date_label = raw_time[:10]
                cards.append(
                    {
                        "date": date_label,
                        "weather": weathers[index] if index < len(weathers) else "",
                        "weather_code": weather_codes[index] if index < len(weather_codes) else "",
                        "area": area_name,
                        "wind": winds[index] if index < len(winds) else "",
                        "wave": waves[index] if index < len(waves) else "",
                        "temp": temps[index] if index < len(temps) else "",
                    }
                )
    # Avoid duplicate date rows when a report contains multiple time series.
    unique: dict[tuple[str, str], dict[str, str]] = {}
    for card in cards:
        unique.setdefault((card["date"], card["weather"]), card)
    return list(unique.values())


def weather_emoji(description: str) -> str:
    if "雪" in description:
        return "❄️"
    if "雨" in description:
        return "🌦️" if "晴" in description else "🌧️"
    if "くもり" in description or "曇" in description:
        return "⛅"
    if "晴" in description:
        return "☀️"
    return "🌤️"


def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.padding = 0
    page.window_width = 1100
    page.window_height = 760
    page.window_min_width = 720
    page.window_min_height = 540

    selected_label = ft.Text("地域を選択してください", size=20, weight=ft.FontWeight.BOLD, color=INK)
    status = ft.Text("地域データを読み込み中...", size=13, color=MUTED)
    cards_row = ft.ResponsiveRow(spacing=14, run_spacing=14)
    region_list = ft.ListView(expand=True, spacing=3, padding=ft.padding.only(bottom=12))

    def show_error(message: str):
        cards_row.controls = [
            ft.Container(
                col={"xs": 12},
                padding=24,
                border_radius=12,
                bgcolor="white",
                content=ft.Column(
                    [ft.Text("天気情報を取得できませんでした", size=17, weight=ft.FontWeight.BOLD),
                     ft.Text(message, color=MUTED, selectable=True)],
                    spacing=8,
                ),
            )
        ]
        page.update()

    def select_region(code: str, name: str):
        selected_label.value = name
        status.value = f"地域コード {code} の予報を取得中..."
        cards_row.controls = [ft.ProgressRing(width=28, height=28, stroke_width=3)]
        page.update()
        try:
            payload = fetch_json(FORECAST_URL.format(code=code))
            forecasts = extract_forecasts(payload)
            if not forecasts:
                status.value = "表示できる天気予報がありません。"
                show_error("気象庁の予報データに天気情報が含まれていません。")
                return
            status.value = f"{len(forecasts)}件の予報を表示しています · 気象庁データ"
            cards_row.controls = []
            for item in forecasts:
                temperature = item["temp"]
                detail = "　/　".join(x for x in (item["wind"], item["wave"]) if x)
                cards_row.controls.append(
                    ft.Container(
                        col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
                        padding=16,
                        border_radius=14,
                        bgcolor="white",
                        shadow=ft.BoxShadow(blur_radius=12, color="#182B3A12", offset=ft.Offset(0, 3)),
                        content=ft.Column(
                            [
                                ft.Text(item["date"], size=13, weight=ft.FontWeight.W_600, color=MUTED),
                                ft.Row(
                                    [
                                        ft.Image(
                                            src=WEATHER_ICON_URL.format(code=item["weather_code"]),
                                            width=52,
                                            height=52,
                                            fit=ft.ImageFit.CONTAIN,
                                        ) if item["weather_code"] else ft.Text(weather_emoji(item["weather"]), size=34),
                                        ft.Text(item["weather"] or "予報情報なし", size=14, color=INK, expand=True),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Text(item["area"], size=12, color=MUTED),
                                ft.Text(temperature, size=13, color="#D96B61" if temperature else MUTED),
                                ft.Text(detail, size=11, color=MUTED, max_lines=2),
                            ],
                            spacing=9,
                        ),
                    )
                )
            page.update()
        except (requests.RequestException, ValueError, KeyError) as exc:
            status.value = "通信に失敗しました。ネットワークを確認して再試行してください。"
            show_error(str(exc))

    def build_region_list():
        try:
            offices = load_offices()
            region_list.controls = [
                ft.ListTile(
                    title=ft.Text(region["name"], size=13, color="white"),
                    subtitle=ft.Text(region["code"], size=11, color="#D7E1E5"),
                    dense=True,
                    on_click=lambda e, c=region["code"], n=region["name"]: select_region(c, n),
                    hover_color="#FFFFFF20",
                    shape=ft.RoundedRectangleBorder(radius=8),
                )
                for region in offices
            ]
            status.value = f"{len(offices)}地域から選択できます"
            page.update()
            if offices:
                select_region(offices[0]["code"], offices[0]["name"])
        except (requests.RequestException, ValueError, KeyError) as exc:
            status.value = "地域データの取得に失敗しました。"
            region_list.controls = [ft.Text(str(exc), color="white", size=11, selectable=True)]
            page.update()

    header = ft.Container(
        height=60,
        bgcolor=NAVY,
        padding=ft.padding.symmetric(horizontal=22),
        content=ft.Row(
            [ft.Text("✦", size=20, color="#D7D0FF"),
             ft.Text("天気予報", size=20, weight=ft.FontWeight.BOLD, color="white"),
             ft.Container(expand=True),
             ft.Text("JMA WEATHER", size=11, color="#D7D0FF")],
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    sidebar = ft.Container(
        width=245,
        bgcolor=SIDEBAR,
        padding=14,
        content=ft.Column(
            [
                ft.Text("地域を選択", size=13, weight=ft.FontWeight.BOLD, color="white"),
                ft.Divider(color="#FFFFFF30", height=12),
                region_list,
            ],
            spacing=5,
            expand=True,
        ),
    )
    main_content = ft.Container(
        expand=True,
        padding=22,
        content=ft.Column(
            [selected_label, status, ft.Divider(color="#DDE4E8", height=14),
             ft.Column([cards_row], scroll=ft.ScrollMode.AUTO, expand=True)],
            spacing=8,
            expand=True,
        ),
    )
    page.add(
        ft.Column(
            [header, ft.Row([sidebar, main_content], expand=True, spacing=0)],
            expand=True,
            spacing=0,
        )
    )
    build_region_list()


if __name__ == "__main__":
    ft.run(main)
