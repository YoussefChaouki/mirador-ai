"use client";

/** The browser makes the PDF: globals.css holds the print layout. */
export function PdfButton() {
  function save() {
    document.querySelectorAll("details").forEach((el) => {
      el.open = true;
    });
    window.print();
  }
  return (
    <button type="button" onClick={save} className="link py-2.5 font-semibold">
      Save as PDF
    </button>
  );
}
