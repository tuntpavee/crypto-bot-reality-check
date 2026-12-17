import os; B=os.environ.get('BENCH',os.getcwd())
import re,glob
S=B+'/dl/freqtrade-strategies/user_data/strategies'
skip={'DoesNothingStrategy','InformativeSample','multi_tf','Freqtrade_backtest_validation_freqtrade1','AlmgrenChrissStrategy','TWAPStrategy'}
for d in (S,S+'/berlinguyinca'):
    for f in sorted(glob.glob(d+'/*.py')):
        t=open(f).read(); m=re.findall(r'^class (\w+)\(IStrategy',t,re.M)
        if not m or f.split('/')[-1][:-3] in skip: 
            import sys; print('SKIP',f,m,file=sys.stderr); continue
        if re.search(r'can_short\s*(:\s*bool\s*)?=\s*True',t): print('SHORT',f,file=__import__('sys').stderr); continue
        print(d,m[0])
