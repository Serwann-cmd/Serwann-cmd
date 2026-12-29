import json
import os
import urllib.request
import urllib.error

from datetime import date, datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape


USERNAME = "Serwann-cmd"

API_URL = "https://api.github.com/graphql"

OUTPUT_FILE = Path("assets/active-days.svg")

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")


def get_github_data(query, variables=None):
    payload = {
        "query": query,
        "variables": variables or {}
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": USERNAME
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"GitHub API HTTP error {error.code}: {details}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Connection error: {error.reason}"
        ) from error

    if result.get("errors"):
        raise RuntimeError(
            f"GitHub GraphQL error: {result['errors']}"
        )

    if not result.get("data"):
        raise RuntimeError("GitHub API returned no data.")

    return result["data"]


def get_account_creation_date():
    query = """
    query($username: String!) {
        user(login: $username) {
            createdAt
        }
    }
    """

    data = get_github_data(
        query,
        {"username": USERNAME}
    )

    user = data.get("user")

    if not user:
        raise RuntimeError("GitHub user not found.")

    created_at = datetime.fromisoformat(
        user["createdAt"].replace("Z", "+00:00")
    )

    return created_at.date()


def get_contribution_dates(year):
    query = """
    query(
        $username: String!,
        $from: DateTime!,
        $to: DateTime!
    ) {
        user(login: $username) {
            contributionsCollection(
                from: $from,
                to: $to
            ) {
                contributionCalendar {
                    weeks {
                        contributionDays {
                            date
                            contributionCount
                        }
                    }
                }
            }
        }
    }
    """

    start = f"{year}-01-01T00:00:00Z"

    if year == date.today().year:
        end = datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    else:
        end = f"{year}-12-31T23:59:59Z"

    data = get_github_data(
        query,
        {
            "username": USERNAME,
            "from": start,
            "to": end
        }
    )

    user = data.get("user")

    if not user:
        raise RuntimeError("GitHub user not found.")

    calendar = user["contributionsCollection"][
        "contributionCalendar"
    ]

    active_dates = set()

    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            if day["contributionCount"] > 0:
                active_dates.add(day["date"])

    return active_dates


def count_active_days():
    print("Getting account creation date...")

    first_date = get_account_creation_date()
    current_year = date.today().year

    print(f"Account created: {first_date}")
    print("Collecting contribution calendars...")

    active_dates = set()

    for year in range(first_date.year, current_year + 1):
        print(f"Processing {year}...")

        year_dates = get_contribution_dates(year)

        active_dates.update(year_dates)

        print(
            f"Found {len(year_dates)} active days in {year}."
        )

    return len(active_dates)


def generate_svg(total_days):
    generated_at = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    width = 440
    height = 170

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="{width}"
         height="{height}"
         viewBox="0 0 {width} {height}">

        <rect width="438" height="168"
              x="1" y="1"
              rx="9"
              fill="#0d1117"
              stroke="#30363d"/>

        <text x="24" y="34"
              fill="#8b949e"
              font-size="13"
              font-family="Segoe UI, sans-serif"
              letter-spacing="1.5">
            LIFETIME ACTIVE DAYS
        </text>

        <text x="24" y="105"
              fill="#e6edf3"
              font-size="52"
              font-weight="bold"
              font-family="Segoe UI, sans-serif">
            {total_days:,}
        </text>

        <text x="27" y="132"
              fill="#8b949e"
              font-size="13"
              font-family="Segoe UI, sans-serif">
            Days of activity on GitHub
        </text>

        <circle cx="393" cy="48" r="20"
                fill="#238636"/>

        <path d="M383 48 L390 55 L404 40"
              fill="none"
              stroke="#ffffff"
              stroke-width="3"
              stroke-linecap="round"
              stroke-linejoin="round"/>

        <text x="416" y="151"
              fill="#6e7681"
              font-size="9"
              text-anchor="end"
              font-family="Segoe UI, sans-serif">
            Updated: {escape(generated_at)}
        </text>

    </svg>
    """

    return svg


def main():
    if not GITHUB_TOKEN:
        raise RuntimeError(
            "GITHUB_TOKEN is not configured."
        )

    print("Starting Lifetime Active Days generator...")

    total_days = count_active_days()

    print(f"Total active days: {total_days}")

    print("Generating SVG banner...")

    svg = generate_svg(total_days)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        svg,
        encoding="utf-8"
    )

    print(f"Successfully saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
