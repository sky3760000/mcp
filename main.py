"""
DataHarmonizer — CLI entry point.

Usage:
  python main.py --file data/employees.xlsx --mode batch
  python main.py --file data/sales.csv --mode stream
  python main.py --init       # initialise DB + RAG only
"""
import argparse
import os
import sys

from database.setup import init_db
from rag import init_rag
import database.jobs as db_jobs
from output_writer import write_output
from config import OUTPUT_DIR


def cmd_init():
    print("Initialising database…")
    init_db()
    print("Building ChromaDB RAG index…")
    init_rag()
    print("Done.")


def cmd_run(file_path: str, mode: str):
    if not os.path.exists(file_path):
        print(f"Error: file not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    # Lazy import so startup is fast when using --init only
    from agents.orchestrator import run_batch, run_stream

    job_id = db_jobs.create_job(file_path, mode)
    print(f"Job ID: {job_id}")
    print(f"File  : {file_path}")
    print(f"Mode  : {mode}")
    print()

    try:
        if mode == "batch":
            def progress(chunk, total, state):
                rows = len(state.get("output_rows", []))
                tickets = len(state.get("tickets_created", []))
                pct = round(chunk / total * 100, 1)
                print(f"  [{pct:5.1f}%] chunk {chunk}/{total} | rows {rows} | tickets {tickets}")

            final_state = run_batch(job_id, file_path, progress_callback=progress)

        else:  # stream
            final_state = None
            for chunk, total, state in run_stream(job_id, file_path):
                rows = len(state.get("output_rows", []))
                tickets = len(state.get("tickets_created", []))
                pct = round(chunk / total * 100, 1)
                print(f"  [{pct:5.1f}%] chunk {chunk}/{total} | rows {rows} | tickets {tickets}")
                final_state = state

        if final_state is None:
            print("No data processed.")
            return

        # Write output
        out_path = write_output(final_state, OUTPUT_DIR)
        db_jobs.complete_job(job_id, out_path)

        print()
        print(f"Output : {out_path}")
        n_tickets = len(final_state.get("tickets_created", []))
        if n_tickets:
            print(f"Tickets: {n_tickets} suggestion tickets created — review at http://localhost:5173/tickets")
        print("Done.")

    except Exception as e:
        db_jobs.complete_job(job_id, error=str(e))
        print(f"Pipeline error: {e}", file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser(description="DataHarmonizer")
    parser.add_argument("--file", help="Path to input file")
    parser.add_argument("--mode", default="batch", choices=["batch", "stream"])
    parser.add_argument("--init", action="store_true", help="Initialise DB and RAG only")
    args = parser.parse_args()

    if args.init:
        cmd_init()
    elif args.file:
        cmd_init()   # always ensure DB/RAG is ready
        cmd_run(args.file, args.mode)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
