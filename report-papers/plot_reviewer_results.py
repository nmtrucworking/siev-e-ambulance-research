"""Draw manuscript figures from the regenerated reviewer tables."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'report_exports/docx_review'
DATA = ROOT / 'report_exports/reviewer_tables'
rows = list(csv.DictReader((DATA / 'T2_paired_effects.csv').open()))
be = list(csv.DictReader((DATA / 'T4_break_even.csv').open()))
scenarios = ['normal', 'peak', 'high_demand']
names = ['Bình thường', 'Cao điểm', 'Nhu cầu cao']
colors = ['#205680', '#c25912', '#2c7e8d']
plt.rcParams.update({'font.family': 'DejaVu Serif', 'font.size': 12})
def get(s,c,m):
    return next(r for r in rows if r['scenario']==s and r['comparator']==c and r['metric']==m)
def fmt(x,n=3): return f'{x:.{n}f}'.replace('.', ',')
def clean(ax):
    ax.spines[['top','right']].set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p: fmt(x,2)))
    ax.grid(axis='x',alpha=.2)

fig,ax=plt.subplots(figsize=(10,5.3))
for j,c in enumerate(['B3','B4']):
    for i,s in enumerate(scenarios):
        r=get(s,c,'avg_response_time_min');v=float(r['mean']);lo=float(r['ci_low']);hi=float(r['ci_high']);y=i+(j-.5)*.24
        ax.errorbar(v,y,xerr=[[v-lo],[hi-v]],fmt=['o','s'][j],capsize=4,color=colors[j],label=f'B6 so với {c}' if i==0 else None)
        ax.annotate(fmt(v),(v,y),xytext=(0,10 if j==0 else -19),textcoords='offset points',ha='center',color=colors[j],fontsize=10)
ax.set_yticks(range(3),names);ax.invert_yaxis();ax.axvline(0,color='#555555',lw=1)
ax.set_xlim(-.005,.225);ax.set_ylim(2.55,-.55)
ax.set_xlabel('Δ thời gian đáp ứng = B6 − đối chứng (phút)\nGiá trị dương: B6 chậm hơn; thanh ngang: KTC bootstrap 95%')
ax.legend(loc='upper left',fontsize=10);clean(ax);fig.tight_layout();fig.savefig(OUT/'final_figure_3.png',dpi=240);plt.close(fig)

fig,ax=plt.subplots(figsize=(9.3,5.7))
ax.axhspan(-1.35,0,color='#fce8e8');ax.axhline(0,color='#555555',lw=1);ax.axvline(0,color='#555555',lw=1)
for i,s in enumerate(scenarios):
    t=get(s,'B4','avg_response_time_min');f=get(s,'B4','feasible_rate_overall');x=float(t['mean']);y=float(f['mean'])
    ax.errorbar(x,y,xerr=[[x-float(t['ci_low'])],[float(t['ci_high'])-x]],yerr=[[y-float(f['ci_low'])],[float(f['ci_high'])-y]],fmt='o',color=colors[i],capsize=4,label=names[i])
ax.set_xlim(-.005,.225);ax.set_ylim(-1.6,.25);ax.set_xlabel('Δ thời gian đáp ứng = B6 − B4 (phút)');ax.set_ylabel('Δ tỷ lệ phục vụ khả thi (điểm %)')
ax.text(.007,-1.5,'Vùng hồng: B6 chậm hơn và phục vụ ít hơn',fontsize=10)
ax.legend(loc='upper right',fontsize=10);clean(ax);ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:fmt(x,1)))
fig.tight_layout();fig.savefig(OUT/'final_figure_4.png',dpi=240);plt.close(fig)

fig,ax=plt.subplots(figsize=(9.2,5))
for i,s in enumerate(scenarios):
    r=next(r for r in be if r['scenario']==s and r['comparator']=='B4')
    t=float(r['delta_t_min'])*float(r['served_comparator']);u=float(r['extra_unserved_per_100'])
    xx=list(range(0,31));ax.plot(xx,[t+u*z for z in xx],label=names[i],color=colors[i],lw=2)
ax.axhline(0,color='#555555',lw=1);ax.set_xlim(0,30);ax.set_ylim(-1,48)
ax.set_xlabel('Giả định chậm thêm của mỗi ca không phục vụ, D (phút)')
ax.set_ylabel('Chỉ số bất lợi về thời gian (phút / 100 ca)')
ax.text(1,44,'Δt × S + D × ΔU > 0 với mọi D ≥ 0',fontsize=11)
ax.legend(loc='upper left',bbox_to_anchor=(0,.88),fontsize=10)
ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.tight_layout();fig.savefig(OUT/'final_figure_5.png',dpi=240);plt.close(fig)
