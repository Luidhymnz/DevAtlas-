
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "evolution.svg"
WEEKS = 26


def git(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT,
        text=True
    ).strip()


def main():
    now = datetime.now(timezone.utc)
    current_monday = (now - timedelta(days=now.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    starts = [
        current_monday - timedelta(weeks=i)
        for i in reversed(range(WEEKS))
    ]

    commits = git(
        "log", "--all", "--format=%H %ct"
    ).splitlines()

    history = []
    for line in commits:
        parts = line.split()
        if len(parts) == 2:
            history.append((parts[0], int(parts[1])))

    history.sort(key=lambda item: item[1])

    weekly_commits = []
    weekly_files = []

    for i, start in enumerate(starts):
        end = start + timedelta(days=7)
        start_ts = int(start.timestamp())
        end_ts = int(end.timestamp())

        weekly_commits.append(
            sum(start_ts <= ts < end_ts for _, ts in history)
        )

        previous = [
            commit for commit, ts in history
            if ts < end_ts
        ]

        if previous:
            names = git(
                "ls-tree", "-r", "--name-only", previous[-1]
            )
            weekly_files.append(
                len(names.splitlines()) if names else 0
            )
        else:
            weekly_files.append(0)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    width, height = 900, 310
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="18" fill="#101827"/>',
        '<style>',
        'text{font-family:Arial,sans-serif}',
        '.title{fill:#f1f5f9;font-size:16px;font-weight:bold}',
        '.muted{fill:#94a3b8;font-size:11px}',
        '.value{fill:#e2e8f0;font-size:12px}',
        '</style>'
    ]

    def draw_chart(x, title, values, color, subtitle):
        chart_width = 380
        top = 83
        chart_height = 145
        maximum = max(max(values), 1)

        svg.append(
            f'<text x="{x}" y="35" class="title">{escape(title)}</text>'
        )
        svg.append(
            f'<text x="{x}" y="55" class="muted">'
            f'{escape(subtitle)}</text>'
        )

        for j in range(4):
            y = top + j * chart_height / 3
            svg.append(
                f'<line x1="{x}" y1="{y:.1f}" '
                f'x2="{x + chart_width}" y2="{y:.1f}" '
                f'stroke="#293548" stroke-width="1"/>'
            )

        points = []
        for i, value in enumerate(values):
            px = x + i * chart_width / (WEEKS - 1)
            py = top + chart_height - (value / maximum) * chart_height
            points.append((px, py))

        point_string = " ".join(
            f"{px:.1f},{py:.1f}" for px, py in points
        )

        svg.append(
            f'<polyline points="{point_string}" fill="none" '
            f'stroke="{color}" stroke-width="3" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )

        for px, py in points:
            svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.5" '
                f'fill="{color}"/>'
            )

        for i in [0, 5, 10, 15, 20, 25]:
            px = x + i * chart_width / (WEEKS - 1)
            label = starts[i].strftime("%d/%m")
            svg.append(
                f'<text x="{px:.1f}" y="252" text-anchor="middle" '
                f'class="muted">{label}</text>'
            )

        svg.append(
            f'<text x="{x}" y="280" class="value">'
            f'Atual: {values[-1]}</text>'
        )

    draw_chart(
        45, "Commits por semana", weekly_commits,
        "#38bdf8", "Frequência de atualizações"
    )

    draw_chart(
        475, "Arquivos versionados", weekly_files,
        "#a78bfa", "Crescimento do conteúdo"
    )

    svg.append(
        '<text x="450" y="300" text-anchor="middle" '
        'class="muted">DEVAtlas · Últimas 26 semanas</text>'
    )
    svg.append("</svg>")

    OUTPUT.write_text("\n".join(svg), encoding="utf-8")
    print(f"Gráfico atualizado: {OUTPUT}")


if __name__ == "__main__":
    main()
