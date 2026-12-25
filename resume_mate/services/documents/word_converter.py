"""Run Word in an isolated process with its own COM apartment."""
import json
import sys
from pathlib import Path


def convert(source, target):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    word = None
    document = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        document = word.Documents.Open(str(source), ReadOnly=True, AddToRecentFiles=False)
        document.ExportAsFixedFormat(str(target), 17)
    finally:
        try:
            if document is not None:
                document.Close(0)
        finally:
            try:
                if word is not None:
                    word.Quit()
            finally:
                pythoncom.CoUninitialize()


def main(arguments=None):
    source, target, result_path = arguments if arguments is not None else sys.argv[1:]
    try:
        convert(Path(source), Path(target))
        result = {"success": True}
    except Exception as exc:
        result = {"success": False, "error": f"{type(exc).__name__}: {exc}"}
    Path(result_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
