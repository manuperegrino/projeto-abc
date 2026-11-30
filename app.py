"""
app.py - Painel de nascimentos de 2026 no Grande ABC (SINASC).

Rodar na pasta projeto_abc:
    streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import streamlit as st

# Gráficos dos colegas (descomente quando os arquivos chegarem; veja o passo 8 no README)
# import graficos_p2
# import graficos_p3

ARQ_DADOS = "dados/tratados/nascimentos_abc.parquet"
DATA_MIN = pd.Timestamp("2026-01-01")
DATA_MAX = pd.Timestamp("2026-08-23")

st.set_page_config(page_title="Nascimentos no Grande ABC - 2026", layout="wide")
st.title("Nascimentos no Grande ABC - 2026")
st.caption("Painel interativo com dados do SINASC (Ministério da Saúde) "
           "para os 7 municípios do ABC paulista.")


# ------------------------------------------------------------------
# Dados
# ------------------------------------------------------------------
@st.cache_data
def carregar_dados():
    return pd.read_parquet(ARQ_DADOS)


df = carregar_dados()

# ------------------------------------------------------------------
# Filtros (barra lateral)
# ------------------------------------------------------------------
st.sidebar.header("Filtros")

todos_municipios = sorted(df["municipio"].unique())
municipios = st.sidebar.multiselect("Município", todos_municipios,
                                    default=todos_municipios)

periodo = st.sidebar.date_input(
    "Período", value=(DATA_MIN.date(), DATA_MAX.date()),
    min_value=DATA_MIN.date(), max_value=DATA_MAX.date(), format="DD/MM/YYYY")

todos_sexos = sorted(df["sexo"].unique())
sexos = st.sidebar.multiselect("Sexo do recém-nascido", todos_sexos,
                               default=todos_sexos)

# date_input devolve só 1 data enquanto o usuário não escolhe o fim do intervalo
if len(periodo) != 2:
    st.info("Selecione a data inicial e a data final do período.")
    st.stop()
inicio, fim = pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1])

# Filtros aplicados UMA vez; df_filtrado vai para todos os gráficos
df_filtrado = df[
    df["municipio"].isin(municipios)
    & df["sexo"].isin(sexos)
    & (df["data_nascimento"] >= inicio)
    & (df["data_nascimento"] <= fim)
]

if df_filtrado.empty:
    st.warning("Nenhum registro para os filtros escolhidos")
    st.stop()

# ------------------------------------------------------------------
# Indicadores
# ------------------------------------------------------------------
total = len(df_filtrado)
pct_cesareo = (df_filtrado["tipo_parto"] == "Cesáreo").mean() * 100
peso_medio = df_filtrado["peso"].mean()
pct_baixo_peso = (df_filtrado["peso"] < 2500).mean() * 100
idade_media = df_filtrado["idade_mae"].mean()


def br(valor, casas=1):
    """Formata número no padrão brasileiro (1.234,5)."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total de nascimentos", br(total, 0))
c2.metric("Partos cesáreos", f"{br(pct_cesareo)}%")
c3.metric("Peso médio ao nascer", f"{br(peso_medio, 0)} g")
c4.metric("Baixo peso (< 2.500 g)", f"{br(pct_baixo_peso)}%")
c5.metric("Idade média da mãe", f"{br(idade_media)} anos")

st.divider()

# ------------------------------------------------------------------
# Gráficos provisórios (troque pelos reais de graficos_p2 / graficos_p3)
# Cada função recebe um DataFrame e devolve uma figura Plotly.
# ------------------------------------------------------------------
def fig_nascimentos_por_mes(d):
    base = d.groupby(["mes_nascimento", "municipio"]).size().reset_index(name="nascimentos")
    fig = px.bar(base, x="mes_nascimento", y="nascimentos", color="municipio",
                 labels={"mes_nascimento": "Mês", "nascimentos": "Nascimentos",
                         "municipio": "Município"})
    # Trata o mês como categoria (texto), não como data: evita eixo com horas
    fig.update_xaxes(type="category")
    return fig


def fig_tipo_parto(d):
    base = (d.groupby("municipio")["tipo_parto"].value_counts(normalize=True)
            .mul(100).rename("percentual").reset_index())
    return px.bar(base, x="municipio", y="percentual", color="tipo_parto",
                  labels={"municipio": "Município", "percentual": "% dos partos",
                          "tipo_parto": "Tipo de parto"})


def fig_idade_mae(d):
    fig = px.histogram(d, x="idade_mae", nbins=30,
                       labels={"idade_mae": "Idade da mãe (anos)"})
    fig.update_yaxes(title_text="Nascimentos")
    return fig


def fig_escolaridade(d):
    base = (d["escolaridade_mae_2010"].value_counts(sort=False)
            .rename_axis("escolaridade").reset_index(name="nascimentos"))
    return px.bar(base, x="escolaridade", y="nascimentos",
                  labels={"escolaridade": "Escolaridade da mãe",
                          "nascimentos": "Nascimentos"})


def fig_peso(d):
    fig = px.histogram(d, x="peso", nbins=40,
                       labels={"peso": "Peso ao nascer (g)"})
    fig.update_yaxes(title_text="Nascimentos")
    fig.add_vline(x=2500, line_dash="dash", annotation_text="2.500 g")
    return fig


def fig_gestacao(d):
    base = (d["duracao_gestacao"].value_counts(sort=False)
            .rename_axis("gestacao").reset_index(name="nascimentos"))
    return px.bar(base, x="gestacao", y="nascimentos",
                  labels={"gestacao": "Duração da gestação", "nascimentos": "Nascimentos"})


def fig_por_municipio(d):
    base = d["municipio"].value_counts().rename_axis("municipio").reset_index(name="nascimentos")
    return px.bar(base, x="nascimentos", y="municipio", orientation="h",
                  labels={"municipio": "Município", "nascimentos": "Nascimentos"})


def fig_baixo_peso_municipio(d):
    base = (d.assign(baixo=d["peso"] < 2500).groupby("municipio")["baixo"].mean()
            .mul(100).rename("percentual").reset_index())
    return px.bar(base, x="municipio", y="percentual",
                  labels={"municipio": "Município", "percentual": "% de baixo peso"})


def mostrar(fig, legenda):
    st.plotly_chart(fig, use_container_width=True)
    st.caption(legenda)


# ------------------------------------------------------------------
# Abas
# ------------------------------------------------------------------
aba_tempo, aba_parto, aba_mae, aba_rn, aba_terr = st.tabs(
    ["Tempo", "Parto", "Mãe", "Recém-nascido", "Território"])

with aba_tempo:
    mostrar(fig_nascimentos_por_mes(df_filtrado),
            "Cada barra é um mês; as cores mostram quanto cada município contribui. "
            "Atenção: agosto está incompleto (dados até 23/08).")

with aba_parto:
    mostrar(fig_tipo_parto(df_filtrado),
            "Para cada município, a proporção de partos cesáreos, vaginais e ignorados.")

with aba_mae:
    mostrar(fig_idade_mae(df_filtrado),
            "Distribuição da idade das mães: quanto mais alta a barra, mais nascimentos nessa idade.")
    mostrar(fig_escolaridade(df_filtrado),
            "Número de nascimentos por nível de escolaridade da mãe.")

with aba_rn:
    mostrar(fig_peso(df_filtrado),
            "Distribuição do peso ao nascer; a linha tracejada marca 2.500 g, "
            "limite abaixo do qual há baixo peso.")
    mostrar(fig_gestacao(df_filtrado),
            "Nascimentos por faixa de duração da gestação (semanas).")

with aba_terr:
    mostrar(fig_por_municipio(df_filtrado),
            "Total de nascimentos por município de residência da mãe.")
    mostrar(fig_baixo_peso_municipio(df_filtrado),
            "Percentual de nascidos com menos de 2.500 g em cada município.")

# ------------------------------------------------------------------
# Sobre os dados
# ------------------------------------------------------------------
st.divider()
with st.expander("Sobre os dados", expanded=False):
    st.markdown(
        "- **Fonte:** SINASC (Sistema de Informações sobre Nascidos Vivos), Ministério da Saúde.\n"
        "- **Período:** 01/01/2026 a 23/08/2026.\n"
        "- **Aviso:** agosto está **incompleto**; não compare agosto com os meses fechados.\n"
        "- **Recorte:** nascidos vivos cujas mães residem em Santo André, São Bernardo do Campo, "
        "São Caetano do Sul, Diadema, Mauá, Ribeirão Pires e Rio Grande da Serra.\n"
        "- **Tratamento:** o código 99 em nº de consultas pré-natal foi tratado como dado ausente."
    )
