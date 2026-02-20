"""
数据加载模块 - 负责读取和处理 CSV 文件
"""
import pandas as pd
import streamlit as st
from io import StringIO


def load_csv_file(uploaded_file, encoding='utf-8'):
    """
    加载 CSV 文件
    
    参数:
        uploaded_file: Streamlit 上传的文件对象
        encoding: 文件编码，默认为 'utf-8'
    
    返回:
        pandas.DataFrame: 加载的数据框，如果失败则返回 None
    """
    try:
        # 尝试使用 UTF-8 编码读取
        df = pd.read_csv(uploaded_file, encoding=encoding)
        return df
    except UnicodeDecodeError:
        # 如果 UTF-8 失败，尝试其他常见编码
        encodings = ['gbk', 'gb2312', 'latin-1', 'cp1252']
        for enc in encodings:
            try:
                uploaded_file.seek(0)  # 重置文件指针
                df = pd.read_csv(uploaded_file, encoding=enc)
                st.success(f"文件使用 {enc} 编码成功读取")
                return df
            except (UnicodeDecodeError, pd.errors.EmptyDataError):
                continue
        
        st.error("无法识别文件编码，请检查文件格式")
        return None
    except pd.errors.EmptyDataError:
        st.error("文件为空")
        return None
    except Exception as e:
        st.error(f"读取文件时出错: {str(e)}")
        return None


def get_file_info(df):
    """
    获取文件基本信息
    
    参数:
        df: pandas.DataFrame 数据框
    
    返回:
        dict: 包含文件信息的字典
    """
    if df is None or df.empty:
        return {
            'rows': 0,
            'columns': 0,
            'column_names': []
        }
    
    return {
        'rows': len(df),
        'columns': len(df.columns),
        'column_names': df.columns.tolist()
    }


def validate_data(df):
    """
    验证数据质量
    
    参数:
        df: pandas.DataFrame 数据框
    
    返回:
        dict: 包含验证结果的字典
    """
    if df is None or df.empty:
        return {
            'is_valid': False,
            'issues': ['数据框为空']
        }
    
    issues = []
    
    # 检查缺失值
    missing_values = df.isnull().sum()
    if missing_values.sum() > 0:
        issues.append(f"发现 {missing_values.sum()} 个缺失值")
    
    # 检查重复行
    duplicate_rows = df.duplicated().sum()
    if duplicate_rows > 0:
        issues.append(f"发现 {duplicate_rows} 行重复数据")
    
    # 检查数值列的异常值（使用 IQR 方法）
    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
    for col in numeric_cols:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
        if len(outliers) > 0:
            issues.append(f"列 '{col}' 中发现 {len(outliers)} 个可能的异常值")
    
    return {
        'is_valid': len(issues) == 0,
        'issues': issues
    }
