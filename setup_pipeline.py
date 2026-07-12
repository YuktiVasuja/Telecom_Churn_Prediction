"""
setup_pipeline.py
------------------
One-command setup: builds the database, trains the model, and scores all
customers. Run this once after installing requirements and placing the
dataset CSV, then start the Flask app separately.

Usage:
    python setup_pipeline.py --csv data/raw/telco_churn.csv
    python setup_pipeline.py --sample     # uses generated synthetic sample data
"""
import argparse
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    print(f"\n$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=BASE_DIR)
    if result.returncode != 0:
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="Path to the real Telco churn CSV")
    parser.add_argument("--sample", action="store_true", help="Generate and use synthetic sample data instead")
    args = parser.parse_args()

    if args.sample:
        run([sys.executable, "data/generate_sample_data.py"])
        csv_path = "data/raw/telco_churn_sample.csv"
    elif args.csv:
        csv_path = args.csv
    else:
        parser.error("Provide --csv <path> for real data, or --sample for a synthetic test run.")
        return

    run([sys.executable, "data/load_data.py", "--csv", csv_path])
    run([sys.executable, "ml/train_model.py"])
    run([sys.executable, "ml/predict.py"])

    print("\nPipeline complete. Start the dashboard with:")
    print("    cd app && python app.py")
    print("Then open http://127.0.0.1:5000")


if __name__ == "__main__":
    main()
