from bs4 import BeautifulSoup
import requests


def decode_secret_message(url: str) -> None:
    # 1. Fetch the published Google Doc HTML
    response = requests.get(url)
    response.raise_for_status()

    # 2. Parse the HTML table containing x-coordinate, Character, and y-coordinate
    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table")
    if not table:
        print("No data table found in the document.")
        return

    grid_data = {}
    max_x = 0
    max_y = 0

    # Skip the header row (index 0) and iterate over data rows
    for row in table.find_all("tr")[1:]:
        cells = [cell.get_text(strip=True) for cell in row.find_all("td")]
        if len(cells) >= 3:
            x = int(cells[0])
            char = cells[1]
            y = int(cells[2])

            grid_data[(x, y)] = char
            max_x = max(max_x, x)
            max_y = max(max_y, y)

    # 3. Print the grid from top to bottom (highest y down to 0)
    for y in range(max_y, -1, -1):
        line = "".join(grid_data.get((x, y), " ") for x in range(max_x + 1))
        print(line)

if __name__ == "__main__":
    decode_secret_message("https://docs.google.com/document/d/e/2PACX-1vSvM5gDlNvt7npYHhp_XfsJvuntUhq184By5xO_pA4b_gCWeXb6dM6ZxwN8rE6S4ghUsCj2VKR21oEP/pub")