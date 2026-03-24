import pandas as pd
#-------------------------
#该脚本用于将'./raw/PQAref'文件下的.parquet文件转化成jsonl形式。
#--------------------------
file = r'/Users/liaoyanghaoyu/Desktop/GenProve-2/data/raw/PQAref/test-00000-of-00001-9be354c8fbcff6e7.parquet'
# 读取 Parquet 文件
df = pd.read_parquet(file, engine='pyarrow')
# 转换为 JSONL 格式
df.to_json('PAQref_test.jsonl', orient='records', lines=True)
print("转换完成！")