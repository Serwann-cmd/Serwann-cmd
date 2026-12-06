import json
import math
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape


USERNAME = "Serwann-cmd"

API_URL = f"https://api.github.com/users/{USERNAME}/repos"

OUTPUT_FILE = Path("assets/languages.svg")

LANGUAGE_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "Python": "#3572A5",
    "C#": "#178600",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "Rust": "#dea584",
    "Pascal": "#E3F171",
    "TypeScript": "#3178c6",
    "Go": "#00ADD8",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
    "Other": "#8b949e",
}


def get_json(url):
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USERNAME
        }
    )

    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode("utf-8"))


def get_repositories():
    repositories = []
    page = 1

    while True:
        url = f"{API_URL}?type=public&per_page=100&page={page}"
        data = get_json(url)

        if not data:
            break

        repositories.extend(data)

        if len(data) < 100:
            break

        page += 1

    return repositories


def collect_languages(repositories):
    totals = {}

    for repository in repositories:
        if repository["fork"]:
            continue

        name = repository["name"]
        url = f"https://api.github.com/repos/{USERNAME}/{name}/languages"

        languages = get_json(url)

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

    return totals


def generate_svg(languages):
    total = sum(languages.values())

    if total == 0:
        raise ValueError("No language data found.")

    sorted_languages = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True
    )

    visible = sorted_languages[:5]
    remaining = sorted_languages[5:]

    if remaining:
        other_size = sum(size for _, size in remaining)
        visible.append(("Other", other_size))

    width = 340
    height = 200

    center_x = 91
    center_y = 112

    radius = 49
    stroke_width = 19

    circumference = 2 * math.pi * radius

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',

        """
        <rect x="1" y="1" width="338" height="198"
              rx="5" fill="#0d1117"
              stroke="#2e343b"/>

        <text x="20" y="30"
              fill="#e6edf3"
              font-size="20"
              font-family="Segoe UI, sans-serif">
            Languages
        </text>
        """,

        f"""
        <circle cx="{center_x}" cy="{center_y}"
                r="{radius}"
                fill="none"
                stroke="#21262d"
                stroke-width="{stroke_width}"/>
        """
    ]

    offset = 0

    for language, size in visible:
        percentage = size / total * 100
        segment_length = circumference * percentage / 100

        color = LANGUAGE_COLORS.get(language, "#8b949e")

        svg.append(
            f"""
            <circle
                cx="{center_x}"
                cy="{center_y}"
                r="{radius}"
                fill="none"
                stroke="{color}"
                stroke-width="{stroke_width}"
                stroke-dasharray="{segment_length} {circumference}"
                stroke-dashoffset="{-offset}"
                transform="rotate(-90 {center_x} {center_y})"
            />
            """
        )

        offset += segment_length

    svg.append(
        f"""
        <text x="{center_x}" y="{center_y + 5}"
              fill="#e6edf3"
              font-size="19"
              font-weight="bold"
              text-anchor="middle"
              font-family="Segoe UI, sans-serif">
            100%
        </text>
        """
    )

    y = 73

    for language, size in visible:
        percentage = size / total * 100
        color = LANGUAGE_COLORS.get(language, "#8b949e")

        svg.append(
            f"""
            <circle cx="181" cy="{y - 4}"
                    r="5" fill="{color}"/>

            <text x="194" y="{y}"
                  fill="#c9d1d9"
                  font-size="12"
                  font-family="Segoe UI, sans-serif">
                {escape(language)}
            </text>

            <text x="322" y="{y}"
                  fill="#8b949e"
                  font-size="12"
                  text-anchor="end"
                  font-family="Segoe UI, sans-serif">
                {percentage:.1f}%
            </text>
            """
        )

        y += 23

    svg.append("</svg>")

    return "\n".join(svg)


def main():
    print("Getting repositories...")

    repositories = get_repositories()

    print(f"Found {len(repositories)} public repositories.")

    print("Collecting language statistics...")

    languages = collect_languages(repositories)

    print("Generating donut chart...")

    svg = generate_svg(languages)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(svg, encoding="utf-8")

    print(f"Done! Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
