import streamlit as st
import pandas as pd
import yaml
import os
from src.config_utils import load_config
from src.aws_service import AWSService
from src.export_utils import convert_to_dataframe, prepare_csv_download

# 1. INITIALIZE PAGE & SESSION STATE
st.set_page_config(
    page_title="AWS Manager | S3 & DynamoDB", 
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded"
)

if 'theme' not in st.session_state:
    st.session_state['theme'] = 'Dark'

# 2. LOAD CONFIGURATION
try:
    config = load_config()
    aws_config = config.get('aws', {})
    s3_config = config.get('s3', {})
    db_config = config.get('dynamodb', {})
except Exception as e:
    st.error(f"Error loading config: {e}")
    st.stop()

# 3. HANDLE SESSION OVERRIDES
cur_profile = st.session_state.get('aws_profile_ovr', aws_config.get('profile'))
cur_region = st.session_state.get('aws_region_ovr', aws_config.get('region'))
cur_bucket = st.session_state.get('s3_bucket_ovr', s3_config.get('bucket_name'))
cur_table = st.session_state.get('db_table_ovr', db_config.get('table_name'))

# 4. INITIALIZE AWS SERVICE
@st.cache_resource
def get_aws_service(profile, region):
    return AWSService(profile=profile, region=region)

aws_service = get_aws_service(cur_profile, cur_region)

# 5. CONSTANTS & STYLING
PRIMARY_ORANGE = "#FF6B00"
BG_MAIN = "#0A0C10"
BG_SIDEBAR = "#11141B"
BG_CARD = "#1A1D23"
TEXT_PRIMARY = "#FFFFFF"
TEXT_SECONDARY = "#A0AEC0"
ACCENT_GREEN = "#2ECC71"

# --- DYNAMIC STYLING (f-string) ---
st.markdown(f"""
<style>
    .stApp {{ background-color: {BG_MAIN}; color: {TEXT_PRIMARY}; }}
    [data-testid="stSidebar"] {{ background-color: {BG_SIDEBAR}; border-right: 1px solid #2D3748; }}
    .nav-item:hover {{ background-color: rgba(255, 107, 0, 0.1); }}
    .nav-item.active {{ background-color: {PRIMARY_ORANGE}; color: white; }}
    .status-badge {{ background-color: rgba(46, 204, 113, 0.1); color: {ACCENT_GREEN}; border: 1px solid rgba(46, 204, 113, 0.2); }}
    .status-dot {{ background-color: {ACCENT_GREEN}; }}
    .custom-card {{ background-color: {BG_CARD}; }}
    .metric-label {{ color: {TEXT_SECONDARY}; }}
    .stTabs [data-baseweb="tab"] {{ color: {TEXT_SECONDARY}; }}
    .stTabs [aria-selected="true"] {{ color: {PRIMARY_ORANGE} !important; border-bottom: 2px solid {PRIMARY_ORANGE} !important; }}
    
    /* Multiselect Tags - Replace Green with Orange */
    span[data-baseweb="tag"] {{
        background-color: {PRIMARY_ORANGE} !important;
        color: white !important;
    }}
    span[data-baseweb="tag"] span {{ color: white !important; }}
    span[data-baseweb="tag"] svg {{ fill: white !important; }}

    /* Orange Checkboxes & Selection */
    div[data-testid="stCheckbox"] label span {{ border-color: {PRIMARY_ORANGE} !important; }}
    div[data-testid="stCheckbox"] input:checked + div {{ background-color: {PRIMARY_ORANGE} !important; }}
    
    [data-testid="stTable"] [data-testid="stTableElement"] div[role="grid"] div[role="row"][aria-selected="true"] {{
        background-color: rgba(255, 107, 0, 0.1) !important;
    }}
</style>
""", unsafe_allow_html=True)

# --- STATIC STYLING (Normal string to avoid NameError) ---
st.markdown("""
<style>
    .nav-item {
        padding: 0.75rem 1rem; border-radius: 0.5rem; margin-bottom: 0.5rem;
        display: flex; align-items: center; gap: 0.75rem; cursor: pointer; transition: all 0.2s;
    }
    .top-header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 2rem; }
    .status-badge { padding: 0.25rem 0.75rem; border-radius: 1rem; font-size: 0.75rem; font-weight: 600; display: flex; align-items: center; gap: 0.5rem; }
    .status-dot { width: 8px; height: 8px; border-radius: 50%; }
    .custom-card { padding: 1.5rem; border-radius: 1rem; border: 1px solid #2D3748; margin-bottom: 1rem; }
    .metric-value { font-size: 2rem; font-weight: 700; margin-top: 0.5rem; }
    .metric-label { font-size: 0.875rem; display: flex; justify-content: space-between; align-items: center; }
    .stTabs [data-baseweb="tab-list"] { background-color: transparent; gap: 1rem; }
    .stTabs [data-baseweb="tab"] { background-color: transparent; border: none; padding: 0.5rem 1rem; }

    /* Harmonized Buttons - Outlined Style matching 'Browse files' */
    button[kind="secondary"],
    button[kind="primary"],
    div.stDownloadButton > button,
    div[data-testid="stFileUploader"] button {
        background-color: transparent !important;
        color: white !important;
        border: 1px solid #2D3748 !important;
        border-radius: 0.5rem !important;
        padding: 0.5rem 1rem !important;
        transition: all 0.2s !important;
        height: auto !important;
        min-height: 2.5rem !important;
    }
    
    button[kind="secondary"]:hover,
    button[kind="primary"]:hover,
    div.stDownloadButton > button:hover,
    div[data-testid="stFileUploader"] button:hover {
        border-color: #FF6B00 !important;
        color: #FF6B00 !important;
        background-color: rgba(255, 107, 0, 0.05) !important;
    }

    button[kind="primary"], div.stDownloadButton > button {
        background-color: transparent !important;
        box-shadow: none !important;
    }
</style>
""", unsafe_allow_html=True)

# 6. SIDEBAR - NAVIGATION LOOK
with st.sidebar:
    st.markdown(f"""
    <div style='display: flex; align-items: center; gap: 1rem; padding: 1rem 0; margin-bottom: 2rem;'>
        <img src='https://img.icons8.com/color/48/amazon-web-services.png' width='40'/>
        <span style='font-size: 1.5rem; font-weight: 800; letter-spacing: -0.5px;'>AWS Bridge</span>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### Navigation")
    
    st.markdown(f"""
    <div class="custom-card" style="padding: 1rem; margin-top: 2rem;">
        <p style='margin: 0; font-size: 0.75rem; color: {TEXT_SECONDARY};'>AWS REGION</p>
        <p style='margin: 0; font-weight: 600; color: {PRIMARY_ORANGE};'>{cur_region}</p>
        <div style="height: 1rem;"></div>
        <p style='margin: 0; font-size: 0.75rem; color: {TEXT_SECONDARY};'>S3 BUCKET</p>
        <p style='margin: 0 0 0.5rem 0; font-size: 0.85rem; word-break: break-all;'>{cur_bucket}</p>
        <p style='margin: 0; font-size: 0.75rem; color: {TEXT_SECONDARY};'>DYNAMODB TABLE</p>
        <p style='margin: 0; font-size: 0.85rem; word-break: break-all;'>{cur_table}</p>
    </div>
    """, unsafe_allow_html=True)

# 7. MAIN UI HEADER
st.markdown(f"""
<div class="top-header">
    <div>
        <h2 style='margin: 0;'>Résumé de l'activité</h2>
        <p style='margin: 0; font-size: 0.8rem; color: {TEXT_SECONDARY};'>{cur_region} | {cur_profile}</p>
    </div>
    <div style="display: flex; gap: 1rem; align-items: center;">
        <div class="status-badge">
            <div class="status-dot"></div>
            CLOUD CONNECTED
        </div>
        <div style="background-color: rgba(255,255,255,0.05); padding: 0.5rem; border-radius: 50%; cursor: pointer;">🔔</div>
        <div style="background-color: {PRIMARY_ORANGE}; width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 0.8rem;">JD</div>
    </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🏠 Tableau de bord", "📤 S3 Upload", "📊 DynamoDB Explorer", "⚙️ Configuration"])

with tab1:
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""<div class="custom-card"><div class="metric-label">Objets S3 <span style='color: #3498DB;'>📦</span></div><div class="metric-value">1,245</div></div>""", unsafe_allow_html=True)
    with m2:
        st.markdown(f"""<div class="custom-card"><div class="metric-label">Entrées DynamoDB <span style='color: #9B59B6;'>📋</span></div><div class="metric-value">45,892</div></div>""", unsafe_allow_html=True)
    with m3:
        st.markdown(f"""<div class="custom-card"><div class="metric-label">Exports CSV <span style='color: #2ECC71;'>📄</span></div><div class="metric-value">12</div></div>""", unsafe_allow_html=True)
    with m4:
        st.markdown(f"""<div class="custom-card"><div class="metric-label">Taille Totale S3 <span style='color: {PRIMARY_ORANGE};'>💾</span></div><div class="metric-value">4.2 GB</div></div>""", unsafe_allow_html=True)

    c1, c2 = st.columns([1.5, 1])
    with c1:
        st.markdown(f"""<div class="custom-card" style="height: 100%;"><h3>🔗 Configuration Active</h3><div style="margin-top: 1.5rem;"><div style="display: flex; justify-content: space-between; margin-bottom: 1rem;"><span style="color: {TEXT_SECONDARY};">Région AWS</span><span style="background: rgba(255,107,0,0.1); color: {PRIMARY_ORANGE}; padding: 2px 8px; border-radius: 4px; font-family: monospace;">{cur_region}</span></div><div style="display: flex; justify-content: space-between; margin-bottom: 1rem;"><span style="color: {TEXT_SECONDARY};">Profil CLI</span><span style="background: rgba(255,255,255,0.05); padding: 2px 8px; border-radius: 4px; font-family: monospace;">{cur_profile}</span></div><div style="display: flex; justify-content: space-between; margin-bottom: 1rem;"><span style="color: {TEXT_SECONDARY};">Bucket S3</span><span style="font-family: monospace; font-size: 0.8rem;">{cur_bucket}</span></div><div style="display: flex; justify-content: space-between;"><span style="color: {TEXT_SECONDARY};">Table DynamoDB</span><span style="font-family: monospace; font-size: 0.8rem;">{cur_table}</span></div></div></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="custom-card" style="height: 100%;"><h3>⏱️ Activité Récente</h3><div style="margin-top: 1.5rem;"><div style="display: flex; gap: 1rem; margin-bottom: 1rem;"><span style="color: {PRIMARY_ORANGE};">●</span><div><div style="font-size: 0.9rem;">Export "clients_2023.csv" terminé</div><div style="font-size: 0.75rem; color: {TEXT_SECONDARY};">il y a 2 min</div></div></div><div style="display: flex; gap: 1rem; margin-bottom: 1rem;"><span style="color: {PRIMARY_ORANGE};">↑</span><div><div style="font-size: 0.9rem;">Upload de "report.pdf" vers S3</div><div style="font-size: 0.75rem; color: {TEXT_SECONDARY};">il y a 15 min</div></div></div><div style="display: flex; gap: 1rem;"><span style="color: #3498DB;">🔍</span><div><div style="font-size: 0.9rem;">Scan de la table DynamoDB</div><div style="font-size: 0.75rem; color: {TEXT_SECONDARY};">il y a 1h</div></div></div></div></div>""", unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    st.header("📤 Upload vers AWS S3")
    st.write(f"Supporte CSV, JSON, TXT et plus encore. Les fichiers seront envoyés vers le bucket `{cur_bucket}`.")
    st.markdown("""<div style="border: 2px dashed #2D3748; border-radius: 1rem; padding: 3rem; text-align: center; margin: 1rem 0;"><div style="font-size: 3rem; margin-bottom: 1rem;">☁️</div><h3 style="margin: 0;">Glisser-déposer vos fichiers</h3><p style="color: #A0AEC0; font-size: 0.9rem;">ou cliquez pour parcourir</p></div>""", unsafe_allow_html=True)
    uploaded_files = st.file_uploader("Choose files", accept_multiple_files=True, label_visibility="collapsed")
    if uploaded_files:
        if st.button("🚀 Démarrer l'Upload", type="primary"):
            for uploaded_file in uploaded_files:
                with st.status(f"Uploading {uploaded_file.name}...", expanded=True) as status:
                    success, message = aws_service.upload_file_to_s3(uploaded_file, cur_bucket, uploaded_file.name)
                    if success: status.update(label=f"✅ {uploaded_file.name} uploaded!", state="complete", expanded=False)
                    else:
                        status.update(label=f"❌ Error: {uploaded_file.name}", state="error", expanded=True)
                        st.error(message)
    st.markdown('</div>', unsafe_allow_html=True)

with tab3:
    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    
    # Header Row: Search | Export | Refresh | Reset
    h_col1, h_col2, h_col3, h_col4 = st.columns([4, 1.2, 0.15, 0.15])
    
    with h_col1:
        search_query = st.text_input("Rechercher dans la table...", label_visibility="collapsed", placeholder="Rechercher dans la table...")
    with h_col2:
        export_btn_placeholder = st.empty()
    with h_col3:
        if st.button("🔄", help="Rafraîchir les données"):
            st.session_state.pop('df', None)
            st.rerun()
    with h_col4:
        if st.button("⏪", help="Reset colonnes"):
            if 'df' in st.session_state:
                st.session_state["visible_cols"] = [c for c in st.session_state['df'].columns if c != "Select"]
            st.rerun()

    if 'df' not in st.session_state:
        st.info("Cliquez sur 'Scanner la Table' pour charger les données.")
        if st.button("🔍 Scanner la Table", type="primary"):
            with st.spinner("Analyse du schéma DynamoDB..."):
                success, items = aws_service.list_dynamodb_items(cur_table)
                if success and items:
                    df = convert_to_dataframe(items)
                    if "Select" not in df.columns:
                        df.insert(0, "Select", True)
                    st.session_state['df'] = df
                    st.session_state["visible_cols"] = [c for c in df.columns if c != "Select"]
                    st.rerun()
                elif not items: st.warning("La table semble vide.")
                else: st.error("Échec de la récupération des données")
    else:
        df = st.session_state['df']
        all_cols_pool = [c for c in df.columns if c != "Select"]
        
        # Column Selector
        visible_cols = st.multiselect(
            "Colonnes affichées & Ordre d'export",
            options=all_cols_pool,
            default=st.session_state.get("visible_cols", all_cols_pool)
        )
        st.session_state["visible_cols"] = visible_cols
        
        filtered_df = df.copy()
        if search_query:
            filtered_df = filtered_df[filtered_df.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)]
            
        display_cols = ["Select"] + visible_cols if visible_cols else ["Select"]
        edited_df = st.data_editor(
            filtered_df[display_cols],
            column_config={"Select": st.column_config.CheckboxColumn("Select", default=False)},
            key="dynamodb_editor",
            width="stretch",
            hide_index=True
        )
        
        selected_df = edited_df[edited_df["Select"] == True]
        
        # Export Logic - STRICT ORDERING based on visible_cols
        if visible_cols:
            export_df = selected_df[visible_cols] # This strictly respects the order of visible_cols
        else:
            export_df = selected_df.drop(columns=["Select"])
            
        csv_data = prepare_csv_download(export_df)
        with export_btn_placeholder:
            st.download_button(
                label=f"📥 Exporter CSV ({len(selected_df)})",
                data=csv_data,
                file_name=f"export_{cur_table}.csv",
                mime="text/csv",
                type="primary",
                use_container_width=True
            )
    st.markdown('</div>', unsafe_allow_html=True)

with tab4:
    st.markdown(f"""<div class="custom-card" style="max-width: 800px; margin: 0 auto;"><div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 2rem;"><div style="background: rgba(255,107,0,0.1); padding: 0.75rem; border-radius: 0.75rem;"><span style="font-size: 1.5rem;">⚙️</span></div><h2 style="margin: 0;">Paramètres de l'Agent AWS</h2></div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        new_prof = st.text_input("AWS Profile", value=cur_profile)
        new_reg = st.text_input("AWS Region", value=cur_region)
    with c2:
        new_buck = st.text_input("S3 Bucket", value=cur_bucket)
        new_tabl = st.text_input("DynamoDB Table", value=cur_table)
    if st.button("💾 Enregistrer les modifications", type="primary"):
        st.session_state['aws_profile_ovr'] = new_prof
        st.session_state['aws_region_ovr'] = new_reg
        st.session_state['s3_bucket_ovr'] = new_buck
        st.session_state['db_table_ovr'] = new_tabl
        st.cache_resource.clear()
        st.toast("Paramètres mis à jour !", icon="⚙️")
        st.rerun()
    st.markdown(f"""<div style="margin-top: 2rem; padding: 1rem; background: rgba(52, 152, 219, 0.05); border-radius: 0.5rem; border: 1px solid rgba(52, 152, 219, 0.2);"><p style="margin: 0; font-weight: 600; color: #3498DB;">ℹ️ Aide à l'installation</p><p style="margin: 0.5rem 0 0 0; font-size: 0.85rem; color: {TEXT_SECONDARY};">Assurez-vous que l'AWS CLI est configurée avec <code>aws configure</code>. L'application détecte automatiquement vos profils dans <code>~/.aws/credentials</code>.</p></div></div>""", unsafe_allow_html=True)
