"""Resume Mate desktop app launcher."""
import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--convert-resume-pdf":
        from resume_mate.services.documents.word_converter import main
        main(sys.argv[2:])
    else:
        from resume_mate.__main__ import main
        main()
