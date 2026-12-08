
import pymupdf


def extract_text_from_pdf(pdf_file):
    """
    Extract text from a Streamlit uploaded PDF using PyMuPDF.
    """

    try:
        # Read uploaded PDF as bytes
        if hasattr(pdf_file, "getvalue"):
            pdf_bytes = pdf_file.getvalue()
        else:
            pdf_bytes = pdf_file.read()

        # Open PDF from memory
        doc = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        extracted_text = []

        for page_number, page in enumerate(doc, start=1):
            text = page.get_text("text")

            if text and text.strip():
                extracted_text.append(
                    f"\n--- Page {page_number} ---\n{text.strip()}"
                )

        doc.close()

        if not extracted_text:
            return (
                "No readable text found. "
                "This PDF may contain scanned images and require OCR."
            )

        return "\n".join(extracted_text)

    except Exception as e:
        return f"PDF Reading Error: {e}"
