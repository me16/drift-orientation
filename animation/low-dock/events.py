"""Merge the per-shot sound cues shots.py writes into events.json. python events.py FRAMESDIR"""
import json,sys
sys.path.insert(0,'.'); d=sys.argv[1]
LEN=dict(s1=72,s2=40,s3=24,s4=54,s5=44,s6=52,s7=22,s8=34,s9=58,s10=84); E=[]
for k in LEN: E+=json.load(open(f'{d}/ev_{k}.json'))
o=lambda k: sum(v for x,v in LEN.items() if list(LEN).index(x)<list(LEN).index(k))
json.dump(dict(end=sum(LEN.values()),fps=24,events=sorted(E),steps=[[4,112,14,.34,-.2],[9,112,12,.15,.2],[o('s10')+3,483,14,.34,-.1],[o('s10')+7,483,13,.15,.1]]),open('events.json','w'))
