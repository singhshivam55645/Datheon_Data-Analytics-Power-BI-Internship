import pandas as pd, numpy as np, warnings, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, seaborn as sns
warnings.filterwarnings('ignore')
df=pd.read_csv('/mnt/user-data/uploads/telco_customer_churn.csv')
df['TotalCharges']=pd.to_numeric(df['TotalCharges'].str.strip(),errors='coerce')
df['churn']=(df.Churn=='Yes').astype(int)
df['cohort']=pd.cut(df.tenure,[-1,12,24,36,48,60,72],labels=['0-12','13-24','25-36','37-48','49-60','61-72'])
df['charge_band']=pd.cut(df.MonthlyCharges,[0,35,55,75,95,200],labels=['<$35','$35-55','$55-75','$75-95','$95+'])
df['Payment']=df.PaymentMethod.str.replace(' (automatic)','',regex=False)

def km(d):
    d=d[d.tenure>0]; t=np.arange(1,73); S=[];s=1.0
    for m in t:
        n=(d.tenure>=m).sum(); e=((d.tenure==m)&(d.churn==1)).sum()
        s*= (1-e/n) if n else 1; S.append(s)
    return t,np.array(S)

plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(2,3,figsize=(19,11))
for a,(col,title) in zip(ax[0],[('Contract','Retention curve by contract'),('Payment','Retention curve by payment method'),('charge_band','Retention curve by monthly charge band')]):
    for k,d in df.groupby(col,observed=True):
        t,S=km(d); a.plot(t,S*100,label=f'{k} (n={len(d):,})',lw=2)
    a.set_title(title,fontweight='bold');a.set_xlabel('Tenure (months)');a.set_ylabel('% customers retained');a.set_ylim(0,102);a.legend(fontsize=8,loc='lower left');a.grid(alpha=.3)
def hm(a,pv,title):
    sns.heatmap(pv*100,annot=True,fmt='.0f',cmap='RdYlGn_r',vmin=0,vmax=80,ax=a,cbar_kws={'label':'Churn %'},linewidths=.5)
    a.set_title(title,fontweight='bold');a.set_xlabel('');a.set_ylabel('')
hm(ax[1,0],df.pivot_table(index='cohort',columns='Contract',values='churn',observed=True),'Churn %: tenure cohort × contract')
hm(ax[1,1],df[df.InternetService!='No'].pivot_table(index='InternetService',columns='TechSupport',values='churn'),'Churn %: internet tier × tech support')
hm(ax[1,2],df.pivot_table(index='charge_band',columns='cohort',values='churn',observed=True),'Churn %: monthly charge × tenure cohort')
plt.tight_layout();plt.savefig('/mnt/user-data/outputs/churn_dashboard.png',dpi=130)

# extra heatmap: service tier x contract x support
fig,a=plt.subplots(figsize=(9,5))
d=df[df.InternetService!='No'].copy(); d['tier']=d.InternetService+' / TS:'+d.TechSupport
hm(a,d.pivot_table(index='tier',columns='Contract',values='churn'),'Churn % by service tier and contract')
plt.tight_layout();plt.savefig('/mnt/user-data/outputs/churn_service_tier_heatmap.png',dpi=130)

# logistic regression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
X=pd.get_dummies(df.drop(columns=['customerID','Churn','churn','cohort','charge_band','Payment','TotalCharges']),drop_first=True).astype(float)
X['tenure']=(X.tenure-X.tenure.mean())/X.tenure.std();X['MonthlyCharges']=(X.MonthlyCharges-X.MonthlyCharges.mean())/X.MonthlyCharges.std()
y=df.churn
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
m=LogisticRegression(max_iter=2000,C=1).fit(Xtr,ytr)
print('AUC',roc_auc_score(yte,m.predict_proba(Xte)[:,1]))
co=pd.Series(m.coef_[0],X.columns).sort_values()
print(np.exp(co).round(2).head(6));print(np.exp(co).round(2).tail(8))
df['churn_prob']=m.fit(X,y).predict_proba(X)[:,1]
df['risk_tier']=pd.cut(df.churn_prob,[0,.2,.5,1],labels=['Low','Medium','High'])
print(df.groupby('risk_tier',observed=True).churn.agg(['count','mean']))
# KM stats
for c in ['Month-to-month','One year','Two year']:
    t,S=km(df[df.Contract==c]); print(c,'12m %.0f 24m %.0f 36m %.0f 72m %.0f'%tuple(S[[11,23,35,71]]*100))
for c in df.Payment.unique():
    t,S=km(df[df.Payment==c]); print(c,'12m %.0f 36m %.0f 72m %.0f'%tuple(S[[11,35,71]]*100))
# outputs
df[['customerID','tenure','Contract','Payment','MonthlyCharges','InternetService','TechSupport','Churn','churn_prob','risk_tier']].sort_values('churn_prob',ascending=False).to_csv('/mnt/user-data/outputs/customer_churn_scores.csv',index=False)
