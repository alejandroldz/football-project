import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'frontend'))
import common
from charts import _render_chart

def capture(monkeypatch, call):
 charts=[]
 monkeypatch.setattr(common.st,'echarts_chart',lambda option,**kwargs:charts.append(option))
 call()
 return charts[0]

def test_ranking_selects_numeric_dimension(monkeypatch):
 chart=capture(monkeypatch,lambda:common.chart_ranking(pd.DataFrame({'team':['Long team'],'elo':[1500]}),'team','elo'))
 assert chart['baseOption']['series'][0]['label']['formatter']=='{@[1]}'
 assert chart['baseOption']['series'][0]['label']['position']=='right'
 assert 'series' not in chart['media'][0]['option']

def test_stacked_labels_select_dimension(monkeypatch):
 chart=capture(monkeypatch,lambda:common.chart_stacked_bars(pd.DataFrame({'season':['2025'],'Local':[50]}),'season',['Local']))
 assert chart['baseOption']['series'][0]['label']['formatter']=='{@label_0}%'
 assert chart['media'][0]['query']=={'maxWidth':480}
 assert chart['media'][0]['option']['legend']['top']==0
 assert chart['media'][0]['option']['legend']['bottom']=='auto'

def test_radar_has_narrow_layout(monkeypatch):
 chart=capture(monkeypatch,lambda:common.chart_radar(['Tiros a puerta'],{'Equipo':[50]}))
 assert chart['media'][0]['option']['radar']['radius']=='50%'
 assert chart['baseOption']['radar']['radius']=='66%'
 assert chart['media'][-1]=={'option':{}}

def test_donut_legend_stays_at_bottom(monkeypatch):
 chart=capture(monkeypatch,lambda:common.chart_donut(['A','B'],[60,40]))
 assert chart['media'][0]['option']['legend']['bottom']==0
 assert chart['media'][0]['option']['legend']['top']=='auto'

def test_card_semantic_classes():
 card=common.match_card('atletico madrid','deportivo la coruna','2026-11-23')
 assert 'lali-match-date' in card
 assert card.count('lali-match-team')==2
 assert 'Deportivo de La Coruña' in card


def test_season_rates_partial_and_full():
    data=pd.DataFrame({'temporada':['full','partial','zero','missing'], 'partidos':[380,100,0,10], 'goles':[1140,300,0,30], 'xg_total':[1064,280,0,None]})
    rates=common.season_rates(data)
    assert list(rates['temporada'])==['full','partial']
    assert list(rates['Goles por partido'])==[3,3]
    assert list(rates['xG por partido'])==[2.8,2.8]
    assert 'Goles por partido' not in data


def test_scatter_scaled_axes_and_tooltip(monkeypatch):
    chart=capture(monkeypatch,lambda:common.chart_scatter(pd.DataFrame({'xG por partido':[2.8],'Goles por partido':[3.0],'temporada':['2026']}),'xG por partido','Goles por partido','temporada',scale=True))
    assert chart['baseOption']['xAxis']['scale'] is True
    assert chart['baseOption']['yAxis']['scale'] is True
    assert chart['baseOption']['series'][0]['encode']['tooltip']==['temporada','xG por partido','Goles por partido']


def test_stacked_rounds_labels_not_data(monkeypatch):
    chart=capture(monkeypatch,lambda:common.chart_stacked_bars(pd.DataFrame({'season':['2025'],'Local':[45.6]}),'season',['Local']))
    data=chart['baseOption']['dataset']['source']
    assert data['Local'].iloc[0]==45.6
    assert data['label_0'].iloc[0]==46


def test_multi_axis_and_line_charts_render(monkeypatch):
    axes = [{"type": "value"}, {"type": "value"}]
    option = {"yAxis": axes, "series": [{"type": "bar", "yAxisIndex": 1}]}
    chart = capture(monkeypatch, lambda: _render_chart(option, height=300, alt="Dos ejes"))
    assert chart["baseOption"]["yAxis"] == axes
    assert chart["media"][0]["option"]["series"][0]["label"]["show"] is False

    data = pd.DataFrame({"date": ["2026"], "elo": [1500]})
    chart = capture(monkeypatch, lambda: common.chart_line(data, "date", ["elo"]))
    assert chart["baseOption"]["series"][0]["type"] == "line"
    assert "series" not in chart["media"][0]["option"]
