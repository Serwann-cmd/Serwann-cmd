import json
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
        url = (
            f"{API_URL}"
            f"?type=public&per_page=100&page={page}"
        )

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

        url = (
            f"https://api.github.com/repos/"
            f"{USERNAME}/{name}/languages"
        )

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

    sorted_languages = sorted_languages[:8]

    width = 700
    row_height = 38
    height = 105 + len(sorted_languages) * row_height

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',

        """
        <rect width="100%" height="100%" rx="8"
              fill="#0d1117" stroke="#30363d"/>

        <text x="28" y="38"
              fill="#e6edf3"
              font-size="22"
              font-family="Segoe UI, sans-serif">
            Languages
        </text>

        <text x="28" y="62"
              fill="#8b949e"
              font-size="12"
              font-family="Segoe UI, sans-serif">
            Distribution across public repositories
        </text>
        """
    ]

    y = 94

    for language, size in sorted_languages:

        percentage = size / total * 100

        color = LANGUAGE_COLORS.get(language, "#8b949e")

        bar_width = 644 * percentage / 100

        svg.append(
            f"""
            <text x="28" y="{y}"
                  fill="#c9d1d9"
                  font-size="13"
                  font-family="Segoe UI, sans-serif">
                {escape(language)}
            </text>

            <text x="672" y="{y}"
                  fill="#8b949e"
                  font-size="13"
                  text-anchor="end"
                  font-family="Segoe UI, sans-serif">
                {percentage:.1f}%
            </text>

            <rect x="28" y="{y + 9}"
                  width="644" height="7"
                  rx="3.5"
                  fill="#21262d"/>

            <rect x="28" y="{y + 9}"
                  width="{bar_width:.2f}" height="7"
                  rx="3.5"
                  fill="{color}"/>
            """
        )

        y += row_height

    svg.append("</svg>")

    return "\n".join(svg)


def main():

    print("Getting repositories...")

    repositories = get_repositories()

    print(f"Found {len(repositories)} public repositories.")

    print("Collecting language statistics...")

    languages = collect_languages(repositories)

    print("Generating SVG...")

    svg = generate_svg(languages)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(svg, encoding="utf-8")

    print(f"Done! Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
