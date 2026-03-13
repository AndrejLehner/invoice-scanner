import streamlit as st
import fitz  # PyMuPDF
import re
import pandas as pd


def extract_amount(pdf_file):
    text = ""
    with fitz.open(stream=pdf_file.read(), filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()

    # Strategie 1: Gezielt nach dem "Gesamt"-Betrag suchen (Udemy-typische Labels)
    labeled_pattern = r"(?:Gesamt|Total|Amount paid|Betrag|Summe|Charged)[^\d]*(\d{1,3}(?:[.,]\d{3})*[.,]\d{2})"
    labeled_matches = re.findall(labeled_pattern, text, re.IGNORECASE)
    if labeled_matches:
        value = labeled_matches[-1].replace(".", "").replace(",", ".")
        return float(value)

    # Strategie 2: Alle Beträge sammeln und den GRÖSSTEN nehmen
    # (Originalpreis ist meist der höchste und korrekte Wert)
    pattern = r"(\d{1,3}(?:\.\d{3})*,\d{2})"
    matches = re.findall(pattern, text)
    if matches:
        amounts = [float(m.replace(".", "").replace(",", ".")) for m in matches]
        return max(amounts)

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