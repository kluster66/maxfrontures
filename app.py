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

# 5. SIDEBAR - THEME & SETTINGS
with st.sidebar:
    st.image("https://img.icons8.com/clouds/200/amazon-web-services.png", width=100)
    st.header("Settings")
    
    # Theme Toggle
    theme_choice = st.radio("Appearance", ["Dark", "Light"], index=0 if st.session_state['theme'] == 'Dark' else 1, horizontal=True)
    st.session_state['theme'] = theme_choice
    
    with st.container():
        bg_color = "#1E232B" if st.session_state['theme'] == 'Dark' else "#F0F2F6"
        text_color = "#FFFFFF" if st.session_state['theme'] == 'Dark' else "#31333F"
        card_border = "#2E333D" if st.session_state["theme"] == "Dark" else "#E0E0E0"
        
        st.markdown(f"""
        <div style='background-color: {bg_color}; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem; border: 1px solid {card_border};'>
            <p style='margin: 0; font-size: 0.8rem; color: #808495;'>PROFILE</p>
            <p style='margin: 0; font-weight: bold; color: {text_color};'>{cur_profile}</p>
            <p style='margin: 0.5rem 0 0 0; font-size: 0.8rem; color: #808495;'>REGION</p>
            <p style='margin: 0; font-weight: bold; color: {text_color};'>{cur_region}</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    st.markdown(f"**S3 Bucket**\n\n`{cur_bucket}`")
    st.markdown(f"**DynamoDB Table**\n\n`{cur_table}`")

# 6. CUSTOM CSS (PASTEL THEME)
main_bg = "#0E1117" if st.session_state['theme'] == 'Dark' else "#FFFFFF"
pastel_primary = "#A7C7E7" # Pastel Blue
pastel_secondary = "#FFB7B2" # Pastel Coral

st.markdown(f"""
<style>
    .stApp {{ background-color: {main_bg}; }}
    .main-header {{
        background: linear-gradient(90deg, {pastel_primary} 0%, {pastel_secondary} 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800; font-size: 3rem; margin-bottom: 0rem;
    }}
    .stTabs [data-baseweb="tab-list"] {{ gap: 2rem; }}
    .stTabs [data-baseweb="tab"] {{
        height: 50px; color: #808495;
    }}
    .stTabs [aria-selected="true"] {{
        color: {pastel_primary} !important;
        border-bottom: 2px solid {pastel_primary} !important;
    }}
    div.stButton > button:first-child {{ border-color: {pastel_primary}; }}
    div.stButton > button:hover {{ border-color: {pastel_secondary}; color: {pastel_secondary}; }}
    div.stButton > button[kind="primary"] {{
        background-color: {pastel_primary}; color: white; border: none;
    }}
</style>
""", unsafe_allow_html=True)

# 7. MAIN UI
col1, col2 = st.columns([2, 1])
with col1:
    st.markdown('<p class="main-header">AWS Management</p>', unsafe_allow_html=True)
    st.caption("Cloud resources control center — S3 & DynamoDB")

tab1, tab2, tab3 = st.tabs(["📤 Upload to S3", "📊 DynamoDB Explorer", "⚙️ AWS Config"])

with tab1:
    with st.container(border=True):
        st.header("📤 Upload Files")
        st.write("Drag and drop files to securely upload them to your S3 bucket.")
        uploaded_files = st.file_uploader("Choose files", accept_multiple_files=True, label_visibility="collapsed")
        
        if uploaded_files:
            if st.button("🚀 Start Upload", width="stretch"):
                for uploaded_file in uploaded_files:
                    with st.status(f"Uploading {uploaded_file.name}...", expanded=True) as status:
                        success, message = aws_service.upload_file_to_s3(uploaded_file, cur_bucket, uploaded_file.name)
                        if success:
                            status.update(label=f"✅ {uploaded_file.name} uploaded!", state="complete", expanded=False)
                        else:
                            status.update(label=f"❌ Error: {uploaded_file.name}", state="error", expanded=True)
                            st.error(message)

with tab2:
    with st.container(border=True):
        st.header("📊 Data Explorer")
        st.write(f"Browsing records from `{cur_table}`")
        
        if st.button("🔍 Scan Table", width="stretch"):
            with st.spinner("Analyzing DynamoDB structure..."):
                success, items = aws_service.list_dynamodb_items(cur_table)
                if success:
                    if items:
                        df = convert_to_dataframe(items)
                        st.session_state['df'] = df
                        st.toast(f"Found {len(items)} items!", icon="✅")
                    else:
                        st.warning("The table appears to be empty.")
                else:
                    st.error(f"Failed to fetch data")
                    st.info(f"Context: Region `{cur_region}` | Profile `{cur_profile}`")

    if 'df' in st.session_state:
        st.write("")
        with st.container(border=True):
            df = st.session_state['df']
            st.subheader("1. Selection & Filtering")
            selected_indices = st.multiselect(
                "Pick rows to export", options=df.index.tolist(), default=df.index.tolist()
            )
            
            if selected_indices:
                selected_df = df.loc[selected_indices]
                st.divider()
                st.subheader("2. Column Arrangement")
                all_cols = selected_df.columns.tolist()
                cols_to_include = st.multiselect("Toggle columns", options=all_cols, default=all_cols)
                
                if cols_to_include:
                    st.info("💡 **Pro-tip:** Use the 'Order' column below to rearrange fields.")
                    order_data = pd.DataFrame({"Field": cols_to_include, "Order": list(range(1, len(cols_to_include) + 1))})
                    edited_order_df = st.data_editor(
                        order_data,
                        column_config={
                            "Field": st.column_config.TextColumn("Field Name", disabled=True),
                            "Order": st.column_config.NumberColumn("Sequence", min_value=1, step=1)
                        },
                        hide_index=True, width="stretch"
                    )
                    sorted_cols = edited_order_df.sort_values("Order")["Field"].tolist()
                    final_selected_df = selected_df[sorted_cols]
                    
                    st.subheader("3. Final Preview")
                    st.dataframe(final_selected_df, width="stretch")
                    
                    csv_data = prepare_csv_download(final_selected_df)
                    st.download_button(
                        label=f"💾 Export {len(final_selected_df)} records to CSV",
                        data=csv_data,
                        file_name=f"export_{cur_table}.csv",
                        mime="text/csv",
                        width="stretch", type="primary"
                    )
                else:
                    st.warning("Select at least one column.")
            else:
                st.info("Select at least one record to begin.")

with tab3:
    with st.container(border=True):
        st.header("⚙️ Session Configuration")
        st.write("Override settings for the current session (does not modify `config.yaml`).")
        new_prof = st.text_input("AWS Profile", value=cur_profile)
        new_reg = st.text_input("AWS Region", value=cur_region)
        st.divider()
        new_buck = st.text_input("S3 Bucket", value=cur_bucket)
        new_tabl = st.text_input("DynamoDB Table", value=cur_table)
        
        if st.button("💾 Apply & Refresh Session", width="stretch", type="primary"):
            st.session_state['aws_profile_ovr'] = new_prof
            st.session_state['aws_region_ovr'] = new_reg
            st.session_state['s3_bucket_ovr'] = new_buck
            st.session_state['db_table_ovr'] = new_tabl
            st.cache_resource.clear()
            st.toast("Settings applied!", icon="⚙️")
            st.rerun()
