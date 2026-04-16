# data_cleaner.py файлын тексеру
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, List

def get_shape(df: pd.DataFrame) -> Tuple[int, int]:
    """DataFrame-дің жол және баған санын қайтарады."""
    return df.shape

def get_null_info(df: pd.DataFrame) -> Dict[str, Any]:
    """DataFrame-дегі null мәндер туралы ақпаратты қайтарады."""
    null_counts = df.isnull().sum().to_dict()
    total_nulls = df.isnull().sum().sum()
    return {
        'null_counts': {k: int(v) for k, v in null_counts.items()},
        'total_nulls': int(total_nulls)
    }

def get_numeric_stats(df: pd.DataFrame) -> Dict[str, Any]:
    """Сандық бағандар бойынша статистика қайтарады."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    stats = {}
    for col in numeric_cols:
        stats[col] = {
            'min': float(df[col].min()),
            'max': float(df[col].max()),
            'mean': float(df[col].mean())
        }
    return stats

def get_top_values(df: pd.DataFrame, top_n: int = 5) -> Dict[str, List[Tuple[Any, int]]]:
    """Әр баған бойынша ең жиі кездесетін мәндерді қайтарады."""
    top_values = {}
    for col in df.columns:
        value_counts = df[col].value_counts().head(top_n)
        top_values[col] = [(val, int(cnt)) for val, cnt in value_counts.items()]
    return top_values

def clean_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    DataFrame-ді тазартады және өзгертілген жолдарды отслеживает.
    
    Қайтарады:
        (DataFrame, Dict) — Тазартылған DataFrame және өзгертілген жолдардың мәліметтері
    """
    # Оригинал копиясын сақтау (салыстырмасы үшін)
    df_original = df.copy()
    changed_rows = []
    
    # Сандық бағандардағы null мәндерді орташа мәнмен толтыру
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    numeric_means = {}
    for col in numeric_cols:
        mean_val = df[col].mean()
        numeric_means[col] = mean_val
        df[col] = df[col].fillna(mean_val)
    
    # Сандық емес бағандардағы null мәндерді 'Unknown'пен толтыру
    non_numeric_cols = df.select_dtypes(exclude=[np.number]).columns
    for col in non_numeric_cols:
        df[col] = df[col].fillna('Unknown')
    
    # Өзгертілген жолдарды анықтау (null толтыру салдарынан)
    for idx in range(len(df_original)):
        # Тек өзгертілген колонкаларды анықтау
        changed_cols = {}
        for col in df.columns:
            val_before = df_original.iloc[idx][col]
            val_after = df.iloc[idx][col]
            
            # Өзгертілген болса, сақта
            if pd.isna(val_before) != pd.isna(val_after) or (not pd.isna(val_before) and not pd.isna(val_after) and val_before != val_after):
                # Определяем источник замены
                replacement_source = ""
                if pd.isna(val_before):
                    if col in numeric_cols:
                        replacement_source = f"Среднее значение ({numeric_means[col]:.2f})"
                    else:
                        replacement_source = "Замена на 'Unknown'"
                
                changed_cols[col] = {
                    'before': val_before, 
                    'after': val_after,
                    'source': replacement_source
                }
        
        if changed_cols:  # Егер өзгертілген колонкалар бар болса
            changed_rows.append({
                'index': int(idx),
                'changed_cols': changed_cols,
                'removed': False,
            })
    
    # Дубликат жолдарды жою (алдымен индексті сақтау)
    duplicates_mask = df.duplicated(keep='first')
    df_before_dedup = df.copy()
    for idx in df[duplicates_mask].index:
        # Проверяем, не добавили ли уже эту строку в changed_rows
        already_added = any(row['index'] == int(idx) for row in changed_rows)
        if not already_added:
            changed_rows.append({
                'index': int(idx),
                'changed_cols': {},
                'removed': True,
            })
    
    df = df.drop_duplicates()
    
    # JSON-ге сериалдау үшін өзгертімді дайындау
    for row in changed_rows:
        for col_name, col_data in row.get('changed_cols', {}).items():
            # before
            if pd.isna(col_data['before']):
                col_data['before'] = 'null'
            else:
                col_data['before'] = str(col_data['before'])
            # after
            if pd.isna(col_data['after']):
                col_data['after'] = 'null'
            else:
                col_data['after'] = str(col_data['after'])
    
    return df, {'changed_rows': changed_rows}