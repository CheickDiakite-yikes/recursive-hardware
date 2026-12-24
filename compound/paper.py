"""Five-page research note. Run make compound before rendering."""
import csv
import json
from pathlib import Path

from flagship.layout import (Book, L, X, W, INK, BLUE, MUTED, RULE, TEAL, RED,
                             PAPER, LIGHT, SEA, H, F, T, REPO, width, require)

SRC = REPO+'/blob/fb16f808a517700a637fc97e5335335808d12f56/'
TITLE = 'Do two shortcuts make each other faster?'
HERE = Path('compound')


class Note(Book):
    def page(self, section, title, links):
        super().start(section,title,cover=True)
        self.box(L,751,W,32,PAPER)
        self.label(L,769,'Research note     /     24 December 2026',MUTED,z=8.8)
        self.text(X,769,f'{self.n:02}    /    05',F,9.6,INK,'right')
        size = min(31,W/width(title,T,1))
        self.text(L,95,title,T,size,INK,limit=W)
        self.refs(*[(name,SRC+file) for name,file in links])

    def issue(self, base):
        self.page('I     /     The question',TITLE,[
            ('Full paper','output/pdf/successor-full.pdf'),('Experiment plan','compound/PLAN.md'),
            ('All measurements','compound/factorial.csv')])
        self.body(130,'Can a computer get better at improving itself? Ours found two shortcuts and used both to search for a third. '
                  'Would the first make the second save more time? Usually, the two '
                  'saved exactly as much time together as they saved apart.',192,14.1)
        self.h(224,'One search, five ways to run it')
        self.body(249,'We used eight lights in a circle so we could check every possible starting pattern. '
                  'The processor tested 256 possible rules against a pattern we gave it. '
                  'It had to use its two earlier rules each time. We changed which steps it could '
                  'do directly in hardware. We used the same simulated processor for all five runs.',310)
        self.sub(343,'Time to choose the third rule')
        self.text(X,343,'Processor ticks',F,10,BLUE,'right')
        for i,(label,k,c) in enumerate([('Both in software','neither',MUTED),
                ('First in hardware','first',BLUE),('Second in hardware','second',BLUE),
                ('Both in hardware','both',BLUE),('Fixed processor','bank',TEAL)]):
            y=373+i*30
            self.text(L,y,label,F,11.5,c)
            self.box(189,y-11,293*base[k]/base['neither'],12,c)
            self.text(X,y,f'{base[k]:,}',F,12.5,c,'right')
        self.caption(521,'Each bar starts at zero. All five versions chose rule 56. The fixed processor could also run '
                     'any candidate rule in hardware, before it knew which one would win. Example from search 10001.',548)
        self.h(589,'The second shortcut saved 63,080 ticks either way')
        self.body(616,'With the first rule in software, the cost fell from 424,518 to 361,438. '
                  'With the first already in hardware, it fell from 361,486 to 298,406. '
                  'The same saving looks bigger as a percentage of a smaller starting number. '
                  'That difference can fool a test for compounding.',697)

    def control(self, groups):
        self.page('II     /     The control','What about the 26 exceptions?',[
            ('Control plan','compound/BARRIER.md'),('Compiler change','compound/barrier.py'),
            ('Checked totals','compound/factorial.json')])
        self.body(129,'We ran 96 original searches and 96 new, longer puzzles '
                  'for the same pairs of rules. In 26 searches the second shortcut saved '
                  'more ticks when the first was active. The fixed processor won all 192. The same 13 pairs accounted for all 26 exceptions.',190)
        self.h(222,'We changed how the software was built')
        self.body(248,'A compiler turns a program into processor instructions. When it can see two steps '
                  'together, it can sometimes simplify them. We made it treat the values between '
                  'the steps as unknown. The values themselves stayed the same.',300)
        self.sub(337,'Each mark represents one search')
        for j,(caption,rows,c) in enumerate(groups):
            x=L+274*j
            self.text(x,367,caption,F,12.5,INK)
            for i,r in enumerate(rows):
                u,v=x+(i%24)*10.55,385+(i//24)*11.5
                if int(r['interaction'])>0:
                    self.box(u,v,8,8,RED)
                else:
                    self.dot(u+4,v+4,3.5,TEAL)
            count=sum(int(r['interaction'])>0 for r in rows)
            self.text(x,502,f'{count} of 192 with extra savings',F,11.5,c)
        self.caption(527,'Squares show extra savings. Circles show exact addition. The top four rows are the original '
                     'searches. Each mark in the lower half uses the same pair of rules as the mark four rows above it.',552)
        self.h(587,'All the extra savings disappeared')
        self.body(614,'The two hardware shortcuts together took exactly as long as before in every search. '
                  'Only versions that ran software for the second rule changed time. '
                  'The apparent interaction depends on how the program is compiled. '
                  'We cannot tell which compiler decision caused it.',694)

    def proof(self):
        self.page('III     /     The hardware','What could a fixed processor copy?',[
            ('Circuit comparison','compound/proof.py'),('Proof records','compound/proof.json'),
            ('Original rules','ring/packed/spec.v')])
        self.body(129,'The machine that changed could add a circuit for each rule it chose. '
                  'Its rival had one circuit that could run any rule in the family. Both fit the '
                  'same size limit in this example. Could the rival follow the very same instructions?',193)
        self.h(228,'Take the two rules from page one')
        for i,(label,history,c) in enumerate([('Specialized circuit',[177,29],BLUE),
                                              ('Fixed circuit',range(256),TEAL)]):
            x=L+278*i
            self.text(x,257,label,F,12.3,c)
            for k in range(256):
                self.box(x+7.6*(k%32),273+10*(k//32),5.95,8,
                         c if k in history else '#D8E1E5')
            self.text(x,374,f'{len(history)} available rules',F,11.3,c)
        self.caption(400,'One square per possible rule, numbered 0 through 255. The two blue squares are rules 29 '
                     'and 177. The fixed circuit also handles both. The diagram shows which rules each circuit can run.',430)
        self.h(467,'A guarantee with a precise limit')
        self.body(495,'We compared the fixed circuit with 288 archived designs. A logic solver checked every '
                  'possible input to every supported instruction. Each circuit returned the same answer '
                  'and the same signals telling the processor when it could continue.',552)
        self.body(582,'Start from the same state and supply the same memory responses. If every call is '
                  'allowed on the specialist, the rival can follow it step by step at the same clock. '
                  'Let the program ask for an absent rule and the guarantee breaks. The solver found '
                  'rule 254 as a counterexample for the pair above.',661)
        self.caption(684,'This checks the circuit interface. A new type of operation, a different clock or a change in memory '
                     'timing would need a separate test. Three designs exceeded the resource limit and count only as logic checks.',704)

    def cost(self, cost):
        stats=cost['chains_search']
        saving=(stats['staged']-stats['bank'])*cost['time_ns_per_tick']/1e9
        price=cost['hardware']['bank']['build_hi']/1e9
        require(stats['n']==264 and round(price-saving,2)==9.03 and
                price>9*saving and price<10*saving,'costs')
        self.page('IV     /     The bill','Who finishes first after setup?',[
            ('Cost assumptions','compound/PRICES.md'),('Handwriting and wiring','compound/OTHERS.md'),
            ('Reproduce the figures','compound/prices.json')])
        self.body(129,'The fixed processor finished all 288 original searches in fewer ticks. '
                  'Among 96 chains of three searches, 88 passed every design check. '
                  'We priced those 88 chains two ways, using recorded build times and a simulated '
                  'processor clock of 25 million ticks a second.',196)
        self.h(228,'If you need only the answers')
        self.body(254,'Assume the design checks are available to both teams. Starting from scratch, '
                  'the fixed processor saves at least 8.10 seconds on each chain priced separately. '
                  'That holds even when we give the other team its starting processor and final '
                  'circuit for free.',314)
        self.h(352,'If you also need every specialized circuit')
        self.body(378,'Now both teams must build and check those circuits. One team can use them '
                  'to run the searches. The other spends an extra 10.07 seconds building the fixed '
                  'processor. What if the same work has to be done repeatedly?',427)
        self.sub(459,'Time saved by using the specialized circuits')
        self.text(X,459,'Seconds',F,10,BLUE,'right')
        x0=215
        for j,n in enumerate((1,5,9,10)):
            v=price-n*saving
            y=490+28*j
            col=BLUE if v>0 else TEAL
            self.text(L,y,'Pass '+str(n),F,11.8,INK)
            self.box(min(x0,x0+v*27),y-11,abs(v)*27,12,col)
            self.text(X,y,('%+.2f'%v).replace('-','−')+' s',F,11.8,col,'right')
        self.rule(x0,472,x0,583,MUTED,1)
        self.caption(602,'Each pass repeats 264 searches. The totals include setup once. The fixed processor takes the '
                     'lead on pass 10. These are projected costs for repeated work without caching.',624)
        self.body(657,'The early lead shrinks by 1.04 seconds per pass. It comes from avoiding '
                  'a one-time build. We found no growing advantage from redesign here. '
                  'Timing on a physical device remains unknown.',700)


    def forecast(self,data):
        self.page('V     /     A new test','Could we predict the extra savings?',[
            ('Prediction plan','compound/FORECAST.md'),('Measured results','compound/forecast.json'),
            ('Technical note','compound/README.md'),('How to check','compound/REPLAY.md')])
        sums=data['summary']
        require(sum(v['points'] for v in sums.values())==49344 and
                all(v['bad']==0 and v['n']==v['strict_wins']==96 and v['min_loss']>512
                    for v in sums.values()),'forecast outcomes')
        self.body(130,'The 26 exceptions on page two had a pattern. For each pair of rules, we could '
                  'explain the extra ticks saved by counting how often the rules ran. We wrote down '
                  'a formula for each pair before trying 192 new puzzles.',190,14)
        self.h(224,'We chose puzzles with no answer built in')
        self.body(251,'We gave the processor random patterns of lights. It had to find the closest match '
                  'it could. We asked it to apply the rules once on some puzzles and seven times '
                  'on others. We counted uses independently of the processor’s clock.',307)
        self.sub(338,'The pair that had shown the largest extra saving')
        self.body(367,'For this pair we predicted 24 extra ticks saved per use after the first 11. '
                  'When the rules ran just once per group of lights, the program used the pair '
                  'only for those 11 initial steps. The extra saving should disappear.',414)
        columns=(L+10,292,424,555)
        for j,txt in enumerate(('New puzzle','Uses of the pair','Predicted ticks','Measured ticks')):
            self.text(columns[j],451,txt,F,10.5,MUTED,'left' if j==0 else 'right')
        selected=[r for r in data['jobs'] if r['seed']==10008]
        require([r['calls'] for r in selected]==[11,11621] and
                all(r['actual']==r['expected']==24*(r['calls']-11) for r in selected),'outlier')
        for i,r in enumerate(selected):
            y=480+32*i
            self.box(L,y-20,W,29,SEA if i==0 else LIGHT)
            values=['One round' if i==0 else 'Seven rounds']+[f'{r[k]:,}' for k in ('calls','expected','actual')]
            for j,txt in enumerate(values):
                self.text(columns[j],y,txt,F,12.3,TEAL if i==0 else INK,'left' if j==0 else 'right')
        self.h(564,'The formulas matched at all 49,344 checks')
        self.body(591,'We checked after each of 256 candidates and once at the end of each search. '
                  'The formulas predicted only the extra saving from combining two shortcuts. '
                  'The fixed processor finished first in every new search.',647)
        self.caption(671,'These checks reuse the same 96 pairs. Even the best result missed the accuracy requirement. '
                     'The timing pattern survived on puzzles where the designs were of no use. '
                     'This makes it a poor test for a machine getting better at designing its successor.',709)


def main():
    with (HERE/'factorial.csv').open() as file:
        rows=list(csv.DictReader(file))
    base={k:int(v) for k,v in rows[0].items() if v.isnumeric()}
    require([base[k] for k in ['seed','neither','first','second','both','bank','winner']]
            ==[10001,424518,361486,361438,298406,241952,56], 'example')
    groups=[]
    for v,caption,c in [('ordinary','Usual compilation',RED),('isolated','Steps kept separate',TEAL)]:
        cases=[r for p in ('original','fresh') for r in rows if r['variant']==v and r['panel']==p]
        require([r['seed'] for r in cases[:96]]==[r['seed'] for r in cases[96:]],'pair order')
        ids=[[x['seed'] for x in cases if x['panel']==p and int(x['interaction'])>0] for p in ('original','fresh')]
        require(len(cases)==192 and ids[0]==ids[1] and len(ids[0])==(13 if v=='ordinary' else 0)
                and all(int(x['interaction'])>=0 and int(x['bank_lead'])>0 for x in cases),'cases')
        groups.append((caption,cases,c))
    require(len(json.loads((HERE/'proof.json').read_bytes())['miters'])==288,'miters')
    out=Path('output/pdf/compound.pdf')
    out.parent.mkdir(exist_ok=True,parents=True)
    paper=Note(out)
    paper.c.setTitle(TITLE)
    paper.c.setSubject('A control for apparent compounding in recursive processor design')
    paper.issue(base)
    paper.control(groups)
    paper.proof()
    paper.cost(json.loads((HERE/'prices.json').read_bytes()))
    paper.forecast(json.loads((HERE/'forecast.json').read_bytes()))
    require(paper.n==5,'document')
    paper.c.save()


if __name__=='__main__':
    main()
