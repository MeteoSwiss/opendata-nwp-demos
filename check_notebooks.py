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
BANNER = "=" * 80


def run_notebook(notebook_path: Path):
    with open(notebook_path) as f:
        nb = nbformat.read(f, as_version=4)

    # configure the notebook execution mode
    ep = ExecutePreprocessor(timeout=600, kernel_name=KERNEL_NAME)

    try:
        # run the notebook
        ep.preprocess(nb, {'metadata': {'path': notebook_path.parent}})
        logger.info(f"Notebook ran successfully: {notebook_path}")
    except CellExecutionError:
        logger.exception(f"\n{BANNER}\nERROR IN NOTEBOOK CELL: {notebook_path}\n{BANNER}")
        raise
    except Exception:
        logger.exception(f"\n{BANNER}\nNOTEBOOK COULD NOT BE RUN (e.g. timeout, kernel crash): {notebook_path}\n{BANNER}")
        raise


def short_reason(e: Exception) -> str:
    """One-line description of why a notebook failed."""
    if isinstance(e, CellExecutionError):
        return f"{e.ename}: {e.evalue}".splitlines()[0]
    return f"{type(e).__name__}: {e}".splitlines()[0]

def main():
    failed_notebooks = {}  # notebook path -> exception
    succeeded_notebooks = []

    for directory in NOTEBOOK_DIRS:
        for nb_path in sorted(directory.glob("*.ipynb")):
            try:
                run_notebook(nb_path)
                succeeded_notebooks.append(nb_path)
            except Exception as e:
                failed_notebooks[nb_path] = e

    # Summary for Jenkins log and email
    def as_list(paths):
        return "\n".join(f"  - {p.relative_to(ROOT_DIR)}" for p in paths) or "  (none)"
    summary = f"Failed:\n{as_list(failed_notebooks)}\n\nSucceeded:\n{as_list(succeeded_notebooks)}\n"
    SUMMARY_FILE.write_text(summary)

    if failed_notebooks:
        reasons = "\n".join(f"  - {p.relative_to(ROOT_DIR)}: {short_reason(e)}" for p, e in failed_notebooks.items())
        logger.error(f"\n{BANNER}\n{len(failed_notebooks)} NOTEBOOK(S) FAILED:\n{reasons}\n{BANNER}")
        sys.exit(1)
    else:
        logger.info("All notebooks ran successfully.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(message)s')

    main()

