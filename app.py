import streamlit as st
import pandas as pd
import datetime

# Page configuration
st.set_page_config(
    page_title="収支履歴",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for styling
st.markdown("""
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 10rem;
        }
        h1 {
            font-family: "Helvetica Neue", Arial, "Hiragino Kaku Gothic ProN", "Hiragino Sans", Meiryo, sans-serif;
            font-weight: 700;
            font-size: 24px;
            margin-bottom: 1rem;
        }
        .stButton button {
            background-color: #f0f2f6;
            color: #31333F;
            border: 1px solid #d6d6d8;
            border-radius: 4px;
        }
        /* Custom badge style for Category column (if we were using HTML table) */
        .category-badge {
            background-color: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 4px;
            padding: 2px 8px;
            font-size: 12px;
            color: #333;
        }
    </style>
""", unsafe_allow_html=True)

# Sidebar for Data Settings
with st.sidebar:
    st.header("データ設定")
    uploaded_file = st.file_uploader("CSVファイルをアップロード", type=['csv'])
    
    st.subheader("期間フィルター")
    # Default to a range that likely includes the mock data (2022)
    default_start = datetime.date(2022, 1, 1)
    default_end = datetime.date.today()
    
    start_date = st.date_input("開始日", value=default_start)
    end_date = st.date_input("終了日", value=default_end)

# Load Data
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        
        # Column Mapping for the specific CSV format provided by user
        # date,category,name,summary,income,expense,balance
        column_mapping = {
            'date': '日付',
            'category': 'カテゴリー',
            'name': '立て替え者',
            'summary': '摘要',
            'balance': '残高'
        }
        df = df.rename(columns=column_mapping)
        
        # Calculate '収支' if income/expense columns exist
        if 'income' in df.columns and 'expense' in df.columns:
            df['income'] = df['income'].fillna(0)
            df['expense'] = df['expense'].fillna(0)
            df['収支'] = df['income'] - df['expense']
        
    except Exception as e:
        st.error(f"ファイルの読み込みに失敗しました: {e}")
        df = pd.DataFrame()
else:
    df = pd.DataFrame()

# Check if we have data
if df.empty:
    st.title("収支履歴")
    st.info("サイドバーからCSVファイルをアップロードしてください。")
    st.stop()

# Date Filtering
if '日付' in df.columns:
    try:
        # Convert to datetime for filtering
        df['日付'] = pd.to_datetime(df['日付'])
        
        # Filter by date range
        mask = (df['日付'].dt.date >= start_date) & (df['日付'].dt.date <= end_date)
        df = df.loc[mask]
        
        # Sort by date (optional but good)
        df = df.sort_values('日付', ascending=False)
    except Exception as e:
        st.warning(f"日付データの処理中にエラーが発生しました: {e}")

# Header Section
st.title("収支履歴")

# Controls (Status only)
# Align the status message to the right
status_text = "CSVデータ使用中"
st.markdown(
    f"""
    <div style="text-align: right; padding-bottom: 10px;">
        <span style="background-color: #e6f4ea; color: #1e7e34; padding: 5px 10px; border-radius: 4px; font-size: 14px;">
            {status_text}
        </span>
    </div>
    """,
    unsafe_allow_html=True
)

# Summary Metrics
st.markdown("### 期間計")
m_col1, m_col2, m_col3 = st.columns(3)

total_income = df['income'].sum() if 'income' in df.columns else 0
total_expense = df['expense'].sum() if 'expense' in df.columns else 0
total_balance = total_income - total_expense

with m_col1:
    st.metric("収入", f"¥{total_income:,.0f}")

with m_col2:
    st.metric("支出", f"¥{total_expense:,.0f}")

with m_col3:
    st.metric("収支差", f"¥{total_balance:,.0f}", delta=f"{total_balance:,.0f}")

st.markdown("---")

# Category Selection (Only relevant for Category View, but we can keep it here or move it inside the tab)
# To keep UI clean, let's move the multiselect inside the Category tab or keep it global if it affects both (it shouldn't affect "All Data").
# The user request implies "All Data" page vs "Category" page.
# Let's use tabs.

tab1, tab2 = st.tabs(["全データ", "カテゴリー別"])

with tab1:
    st.subheader("全データ一覧")
    
    # Select columns to display
    # User requested to remove '収支' (Net Income) column.
    # We will show Income and Expense instead.
    display_cols = ['日付', 'カテゴリー', '立て替え者', '摘要', 'income', 'expense', '残高']
    
    # Ensure these columns exist
    available_cols = [c for c in display_cols if c in df.columns]
    
    # Calculate height to show all rows (approx 35px per row + header)
    height = (len(df) + 1) * 35 + 3
    
    st.dataframe(
        df[available_cols],
        column_config={
            "日付": st.column_config.DateColumn("日付", format="YYYY/MM/DD", width="small"),
            "カテゴリー": st.column_config.TextColumn("カテゴリー", width="small"),
            "立て替え者": st.column_config.TextColumn("立て替え者", width="small"),
            "摘要": st.column_config.TextColumn("摘要", width="large"),
            "income": st.column_config.NumberColumn("収入", format="¥%d", width="medium"),
            "expense": st.column_config.NumberColumn("支出", format="¥%d", width="medium"),
            "残高": st.column_config.NumberColumn("残高", format="¥%d", width="medium"),
        },
        use_container_width=True,
        hide_index=True,
        height=height
    )

with tab2:
    unique_categories = df['カテゴリー'].unique() if 'カテゴリー' in df.columns else []
    selected_categories = st.multiselect(
        "表示するカテゴリーを選択",
        options=unique_categories,
        default=[]
    )

    # Data Table Display (Category Loop)
    if 'カテゴリー' in df.columns and len(selected_categories) > 0:
        for category in selected_categories:
            st.subheader(f"📂 {category}")
            
            # Filter data for this category
            category_df = df[df['カテゴリー'] == category]
            
            # Calculate Category Metrics
            cat_income = category_df['income'].sum() if 'income' in category_df.columns else 0
            cat_expense = category_df['expense'].sum() if 'expense' in category_df.columns else 0
            cat_balance = cat_income - cat_expense
            
            # Display Metrics
            c_col1, c_col2, c_col3 = st.columns(3)
            with c_col1:
                st.metric("収入", f"¥{cat_income:,.0f}")
            with c_col2:
                st.metric("支出", f"¥{cat_expense:,.0f}")
            with c_col3:
                st.metric("収支差", f"¥{cat_balance:,.0f}", delta=f"{cat_balance:,.0f}")
            
            # Select columns to display (Remove '収支' and '残高' as requested)
            cat_display_cols = ['日付', 'カテゴリー', '立て替え者', '摘要', 'income', 'expense']
            cat_available_cols = [c for c in cat_display_cols if c in category_df.columns]
            
            # Calculate height for category table
            cat_height = (len(category_df) + 1) * 35 + 3
            
            st.dataframe(
                category_df[cat_available_cols],
                column_config={
                    "日付": st.column_config.DateColumn("日付", format="YYYY/MM/DD", width="small"),
                    "カテゴリー": st.column_config.TextColumn("カテゴリー", width="small"),
                    "立て替え者": st.column_config.TextColumn("立て替え者", width="small"),
                    "摘要": st.column_config.TextColumn("摘要", width="large"),
                    "income": st.column_config.NumberColumn("収入", format="¥%d", width="medium"),
                    "expense": st.column_config.NumberColumn("支出", format="¥%d", width="medium"),
                },
                use_container_width=True,
                hide_index=True,
                height=cat_height
            )
    else:
        st.info("表示するデータがありません。")
