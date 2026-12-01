import pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
df=pd.read_csv('/mnt/user-data/uploads/telco_customer_churn.csv')
df['TotalCharges']=pd.to_numeric(df['TotalCharges'].str.strip(),errors='coerce')
print('blank TotalCharges:',df.TotalCharges.isna().sum(), 'tenure==0:',(df.tenure==0).sum())
df['churn']=(df.Churn=='Yes').astype(int)
print('Baseline churn %.2f%% (%d/%d)'%(df.churn.mean()*100,df.churn.sum(),len(df)))
df['cohort']=pd.cut(df.tenure,[-1,12,24,36,48,60,72],labels=['0-12','13-24','25-36','37-48','49-60','61-72'])
df['charge_band']=pd.cut(df.MonthlyCharges,[0,35,55,75,95,200],labels=['<$35','$35-55','$55-75','$75-95','$95+'])
def g(c): 
    t=df.groupby(c,observed=True).churn.agg(['count','sum','mean']);t['mean']=(t['mean']*100).round(1);return t
for c in ['cohort','Contract','PaymentMethod','charge_band','InternetService','TechSupport','OnlineSecurity','PaperlessBilling','SeniorCitizen']:
    print('\n',g(c))
print(df.pivot_table(index='cohort',columns='Contract',values='churn',aggfunc='mean',observed=True).mul(100).round(1))
print(df.pivot_table(index='InternetService',columns='Contract',values='churn',aggfunc='mean',observed=True).mul(100).round(1))
print(df.pivot_table(index='PaymentMethod',columns='Contract',values='churn',aggfunc='mean',observed=True).mul(100).round(1))
print(df.pivot_table(index='charge_band',columns='cohort',values='churn',aggfunc='mean',observed=True).mul(100).round(1))
# high risk
fo=df[(df.InternetService=='Fiber optic')&(df.TechSupport=='No')]
print('\nFiber no TS',len(fo),fo.churn.mean()*100)
hr=df[(df.InternetService=='Fiber optic')&(df.TechSupport=='No')&(df.Contract=='Month-to-month')]
print('Fiber noTS M2M',len(hr),hr.churn.mean()*100, hr.churn.sum()/df.churn.sum()*100)
hr2=hr[hr.PaymentMethod=='Electronic check'];print('+echeck',len(hr2),hr2.churn.mean()*100)
hr3=hr2[hr2.tenure<=12];print('+tenure<=12',len(hr3),hr3.churn.mean()*100)
print('Lowest risk: 2yr',df[df.Contract=='Two year'].churn.mean()*100)
# segments ranking
rows=[]
for a in ['Contract','InternetService','TechSupport','OnlineSecurity','PaymentMethod','cohort','charge_band','SeniorCitizen','PaperlessBilling']:
    pass
import itertools
dims=['Contract','InternetService','TechSupport','PaymentMethod','cohort','charge_band']
for a,b in itertools.combinations(dims,2):
    t=df.groupby([a,b],observed=True).churn.agg(['count','mean'])
    t=t[t['count']>=150]
    for k,r in t.iterrows(): rows.append((a,k[0],b,k[1],int(r['count']),r['mean']*100))
r=pd.DataFrame(rows,columns=['d1','v1','d2','v2','n','rate']).sort_values('rate',ascending=False)
print(r.head(8).round(1).to_string())
# KM
from importlib import util
print('lifelines',util.find_spec('lifelines') is not None,'sklearn',util.find_spec('sklearn') is not None,'matplotlib',util.find_spec('matplotlib') is not None,'seaborn',util.find_spec('seaborn') is not None)
