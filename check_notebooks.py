import logging
import sys
from pathlib import Path
from nbconvert.preprocessors import ExecutePreprocessor, CellExecutionError
import nbformat

logger = logging.getLogger(__name__)

KERNEL_NAME = "notebooks-nwp-env"
ROOT_DIR = Path(__file__).resolve().parent
NOTEBOOK_DIRS = [ROOT_DIR, ROOT_DIR / "developer_notebooks"]
SUMMARY_FILE = ROOT_DIR / "notebook-summary.txt"


def run_notebook(notebook_path: Path):
    with open(notebook_path) as f:
        nb = nbformat.read(f, as_version=4)

    # configure the notebook execution mode
    ep = ExecutePreprocessor(timeout=600, kernel_name=KERNEL_NAME)

    try:
        # run the notebook
        ep.preprocess(nb, {'metadata': {'path': notebook_path.parent}})
        logger.info(f"Notebook ran successfully: {notebook_path}")
    except CellExecutionError as e:
        logger.exception(f"Error in notebook: {notebook_path}")
        raise

def main():
    had_errors = False
    failed_notebooks = []
    succeeded_notebooks = []

    for directory in NOTEBOOK_DIRS:
        for nb_path in sorted(directory.glob("*.ipynb")):
            try:
                run_notebook(nb_path)
                succeeded_notebooks.append(nb_path)
            except Exception:
                had_errors = True
                failed_notebooks.append(nb_path)

    # Write a short summary (used in the Jenkins notification email)
    def as_list(paths):
        return "\n".join(f"  - {p.relative_to(ROOT_DIR)}" for p in paths) or "  (none)"
    summary = f"Failed:\n{as_list(failed_notebooks)}\n\nSucceeded:\n{as_list(succeeded_notebooks)}\n"
    SUMMARY_FILE.write_text(summary)

    if had_errors:
        logger.error(f"Some notebooks failed.\n{summary}")
        sys.exit(1)
    else:
        logger.info(f"All notebooks ran successfully.\n{summary}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(message)s')

    main()

