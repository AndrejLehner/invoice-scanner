import streamlit as st
import fitz  # PyMuPDF
import re
import pandas as pd


def parse_amount(raw: str) -> float:
    """Parst deutsche (1.234,56) und englische (1,234.56 / 1234.56) Beträge."""
    raw = raw.strip()
    parts = raw.replace(",", ".").split(".")
    if len(parts) > 2:
        raw = "".join(parts[:-1]) + "." + parts[-1]
    else:
        raw = raw.replace(",", ".")
    return float(raw)


def extract_amount(pdf_file) -> float:
    text = ""
    with fitz.open(stream=pdf_file.read(), filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()

    # Strategie 1: "Endbetrag" als Spaltenheader (Handwerkerrechnungen)
    # → alle Beträge danach sammeln, letzten nehmen (= rechte Tabellenspalte)
    endbetrag = re.search(r"Endbetrag(.{0,400})", text, re.IGNORECASE | re.DOTALL)
    if endbetrag:
        amounts = re.findall(r"(\d{1,3}(?:\.\d{3})*,\d{2})", endbetrag.group(1))
        if amounts:
            return float(amounts[-1].replace(".", "").replace(",", "."))

    # Strategie 2: Label-basierte Suche — deutsch & englisch
    labeled = re.findall(
        r"(?:Amount\s+paid|Gezahlter\s+Gesamtbetrag|Gesamtbetrag|"
        r"Rechnungsbetrag|Zahlbetrag|Zu\s+zahlen|Grand\s+Total|Charged)"
        r"[^\d€]*€?\s*(\d[\d.,]+)",
        text, re.IGNORECASE
    )
    if labeled:
        return parse_amount(labeled[-1])

    # Strategie 3: Fallback — größter Betrag mit € im Dokument
    all_amounts = re.findall(r"€\s*(\d[\d.,]+)", text)
    if all_amounts:
        return max(parse_amount(m) for m in all_amounts)

    # Strategie 4: Letzter Fallback — größter deutschformatiger Betrag
    all_de = re.findall(r"(\d{1,3}(?:\.\d{3})*,\d{2})", text)
    if all_de:
        return max(float(m.replace(".", "").replace(",", ".")) for m in all_de)

    return 0.0


st.set_page_config(page_title="Invoice Master", layout="centered")
st.title("🚀 Rechnungs-Scanner (uv edition)")

uploaded_files = st.file_uploader(
    "PDF-Rechnungen hier hochladen",
    type="pdf",
    accept_multiple_files=True
)

if uploaded_files:
    data = []
    for f in uploaded_files:
        amount = extract_amount(f)
        data.append({"Datei": f.name, "Betrag [€]": amount})

    df = pd.DataFrame(data)
    st.table(df)

    total_sum = df["Betrag [€]"].sum()
    st.metric("Gesamtbetrag", f"{total_sum:,.2f} €")

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Als CSV speichern", csv, "abrechnung.csv", "text/csv")