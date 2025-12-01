import streamlit as st
import requests
import pandas as pd
from io import StringIO
from datetime import datetime
import time
import os

# ================= CONFIGURAÇÕES =================
ACCESS_KEY = "cb7712ac649248f994dc2e04deb0b13a"
SECRET_KEY = "4d914edde1bd45c58d594a903d8c4a0870795cd53299446ea38be09d21fbe1d06d878440f9364ea4b1d25885d4724449348b76a531a64daab8e910a06ae834b6"

BASE_GENERATE_URL = "https://app.capacitor.digital/api/report-extractor/credit-rules/generate/RelatorioPoliticaPJ"
BASE_REQUEST_URL = "https://app.capacitor.digital/api/report-extractor/credit-rules/requests/"
BASE_DOWNLOAD_URL = "https://app.capacitor.digital/api/report-extractor/credit-rules/download/RelatorioPoliticaPJ/"

# ================= FUNÇÕES =================
def criar_pasta():
    if not os.path.exists("relatorios"):
        os.makedirs("relatorios")

def salvar_arquivos(csv_content):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = f"relatorios/Relatorio_{timestamp}.csv"
    excel_path = f"relatorios/Relatorio_{timestamp}.xlsx"

    # Detectar separador
    sep = ";" if ";" in csv_content.splitlines()[0] else ","

    df = pd.read_csv(StringIO(csv_content), sep=sep)
    df.to_csv(csv_path, index=False)
    df.to_excel(excel_path, index=False)

    return csv_path, excel_path, df

def solicitar_relatorio(start, end):
    headers = {
        "AccessKey": ACCESS_KEY,
        "SecretKey": SECRET_KEY,
        "Content-Type": "application/json"
    }
    payload = {"dateRangeStart": start, "dateRangeEnd": end}

    st.info("📡 Solicitando relatório...")
    r = requests.post(BASE_GENERATE_URL, headers=headers, json=payload)

    if r.status_code not in [200, 201]:
        st.error(f"Erro ao gerar relatório: {r.status_code} - {r.text}")
        return None

    return r.json()["requestIdentification"]

def aguardar_relatorio(request_id, intervalo=5, timeout=600):
    status_url = BASE_REQUEST_URL + request_id
    st.info("⏳ Aguardando relatório...")

    start_time = time.time()
    while True:
        r = requests.get(status_url, headers={"AccessKey": ACCESS_KEY, "SecretKey": SECRET_KEY})
        if r.status_code != 200:
            st.error(f"Erro ao verificar status: {r.status_code} - {r.text}")
            return None

        status = r.json().get("status", "").upper()
        st.info(f"Status atual: {status}")

        if status == "COMPLETED":
            return True
        elif status in ["FAILED", "ERROR"]:
            st.error(f"Relatório falhou: {status}")
            return False

        if time.time() - start_time > timeout:
            st.warning("⏱ Relatório não ficou pronto em 10 minutos.")
            return False

        time.sleep(intervalo)

def baixar_relatorio(request_id):
    url = BASE_DOWNLOAD_URL + request_id
    headers = {
        "AccessKey": ACCESS_KEY,
        "SecretKey": SECRET_KEY,
        "Content-Type": "application/json"
    }

    r = requests.get(url, headers=headers)

    if r.status_code == 200:
        csv_content = r.content.decode("utf-8")
        csv_path, excel_path, df = salvar_arquivos(csv_content)
        st.success("✅ Relatório baixado com sucesso!")
        st.download_button("📥 Baixar CSV", csv_content, file_name=os.path.basename(csv_path))
        st.download_button("📥 Baixar Excel", df.to_excel(index=False), file_name=os.path.basename(excel_path))
    else:
        st.error(f"❌ Falha ao baixar relatório: {r.status_code} - {r.text}")

# ================= STREAMLIT =================
st.title("📊 Capacitor – Relatórios PJ")

# Entradas de datas
col1, col2 = st.columns(2)
start_br = col1.text_input("Data Início (DD/MM/AAAA)")
end_br = col2.text_input("Data Fim (DD/MM/AAAA)")

if st.button("Gerar Relatório"):
    if not start_br or not end_br:
        st.warning("Preencha as duas datas!")
    else:
        try:
            start = datetime.strptime(start_br, "%d/%m/%Y").strftime("%Y-%m-%d")
            end = datetime.strptime(end_br, "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError:
            st.error("Formato de data inválido! Use DD/MM/AAAA.")
        else:
            criar_pasta()
            request_id = solicitar_relatorio(start, end)
            if request_id:
                pronto = aguardar_relatorio(request_id)
                if pronto:
                    baixar_relatorio(request_id)
