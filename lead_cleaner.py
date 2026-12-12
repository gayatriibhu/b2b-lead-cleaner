from pathlib import Path
import pandas as pd


class LeadCleaner:
    def __init__(self, input_csv: str = "raw_leads.csv"):
        self.base_dir = Path(__file__).resolve().parent
        self.input_path = self.base_dir / input_csv
        self.cleaned_csv_path = self.base_dir / "cleaned_leads.csv"
        self.summary_txt_path = self.base_dir / "executive_summary.txt"

    def clean_leads(self) -> tuple[pd.DataFrame, dict]:
        if not self.input_path.exists():
            raise FileNotFoundError(f"Input file not found: {self.input_path}")

        df = pd.read_csv(self.input_path)
        initial_count = len(df)

        # 1. Strip extra spaces and treat blank strings as missing
        for col in ["client_name", "email", "region"]:
            if col in df.columns:
                df[col] = df[col].astype("string").str.strip()
                df.loc[df[col] == "", col] = pd.NA

        # 2. Drop rows missing essential fields
        df = df.dropna(subset=["client_name", "email", "region"]).copy()

        # 3. Normalize email and region casing
        df["email"] = df["email"].str.lower()
        df["region"] = df["region"].str.upper()

        # 4. Convert deal_amount safely to numeric and remove invalid/missing amounts
        df["deal_amount"] = pd.to_numeric(df["deal_amount"], errors="coerce")
        df = df.dropna(subset=["deal_amount"]).copy()

        # 5. Remove duplicate leads by email (keep first valid record)
        df = df.drop_duplicates(subset=["email"], keep="first").copy()

        # 6. Sort cleanly by lead_id if present
        if "lead_id" in df.columns:
            df = df.sort_values(by="lead_id").reset_index(drop=True)

        cleaned_count = len(df)
        removed_count = initial_count - cleaned_count

        total_pipeline = float(df["deal_amount"].sum()) if cleaned_count > 0 else 0.0
        avg_deal = float(df["deal_amount"].mean()) if cleaned_count > 0 else 0.0

        by_region = (
            df.groupby("region")["deal_amount"]
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )
        by_region_clean = {k: float(v) for k, v in by_region.items()}

        stats = {
            "initial_count": initial_count,
            "cleaned_count": cleaned_count,
            "removed_count": removed_count,
            "total_pipeline": total_pipeline,
            "avg_deal": avg_deal,
            "by_region": by_region_clean,
        }
        return df, stats

    def save_outputs(self, df: pd.DataFrame, stats: dict) -> None:
        df.to_csv(self.cleaned_csv_path, index=False)

        lines = [
            "=== B2B Lead Cleaning Executive Summary ===",
            f"Raw Leads Processed : {stats['initial_count']}",
            f"Valid Clean Leads   : {stats['cleaned_count']}",
            f"Invalid/Dup Removed : {stats['removed_count']}",
            f"Total Pipeline Value: {stats['total_pipeline']:.2f}",
            f"Average Deal Value  : {stats['avg_deal']:.2f}",
            "Pipeline by Region  :",
        ]

        for region, amount in stats["by_region"].items():
            lines.append(f"  - {region}: {amount:.2f}")

        self.summary_txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def run(self) -> None:
        cleaned_df, stats = self.clean_leads()
        self.save_outputs(cleaned_df, stats)
        print(
            f"Done. Clean leads: {stats['cleaned_count']} | "
            f"Saved: {self.cleaned_csv_path.name}, {self.summary_txt_path.name}"
        )


if __name__ == "__main__":
    cleaner = LeadCleaner("raw_leads.csv")
    cleaner.run() 