from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

brief_folder = ROOT / "dataset" / "campaign_briefs"

print("=" * 75)
print("CAMPAIGN BRIEF INSPECTION")
print("=" * 75)

for file in brief_folder.glob("*.md"):

    content = file.read_text(
        encoding="utf-8"
    )

    if "Target" in content or "Apple" in content:

        print("\nFILE:", file.name)
        print("-" * 75)
        print(content)