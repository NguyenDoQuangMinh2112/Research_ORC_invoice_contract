import sys
import json
import subprocess
from pathlib import Path


MIN_PYTHON = (3, 9)


def _validate_runtime():

    if sys.version_info < MIN_PYTHON:

        project_python = Path(__file__).resolve().parent / ".venv" / "Scripts" / "python.exe"

        if project_python.exists():

            completed = subprocess.run(
                [str(project_python), str(Path(__file__).resolve()), *sys.argv[1:]],
                check=False,
            )

            sys.exit(completed.returncode)

        required = ".".join(str(x) for x in MIN_PYTHON)

        print(
            f"Python {required}+ is required for this project. "
            "Use .venv/Scripts/python.exe to run this script."
        )

        sys.exit(1)


def _resolve_contract_path(input_value):

    direct = Path(input_value)

    candidates = [
        direct,
        Path("data") / "contracts" / input_value,
        Path("data") / "contracts" / f"{input_value}.pdf",
    ]

    for candidate in candidates:

        if candidate.exists():

            return candidate

    raise FileNotFoundError(
        f"Contract PDF not found for input '{input_value}'. "
        "Expected a direct path or data/contracts/<name>.pdf"
    )


def main():

    if len(sys.argv) < 2:

        print("Usage: python run_contract.py <contract_name_or_pdf_path>")

        sys.exit(1)

    _validate_runtime()

    from pipelines.contract_pipeline import process_contract

    pdf_path = _resolve_contract_path(sys.argv[1])

    result = process_contract(str(pdf_path))

    output_path = Path("outputs") / "contract_output.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:

        json.dump(result, f, indent=4)

    print("Saved:", output_path)


if __name__ == "__main__":

    main()