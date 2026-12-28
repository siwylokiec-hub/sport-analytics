name: Aktualizacja Statystyk Sportowych

on:
  workflow_dispatch:
  schedule:
    - cron: "0 6 * * *"

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - name: Pobierz repozytorium
        uses: actions/checkout@v4

      - name: Skonfiguruj Pythona
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Zainstaluj biblioteki
        run: python -m pip install --upgrade pip requests

      - name: Uruchom skrypt aktualizujący
        env:
          APISPORTS_KEY: ${{ secrets.APISPORTS_KEY }}
        run: python update_stats.py

      - name: Zapisz zmiany w data.json
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add data.json
          git diff --staged --quiet || git commit -m "Update data.json"
          git push
