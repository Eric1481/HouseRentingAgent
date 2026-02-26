"""快速演示租房AI Agent"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

from agent import HouseRentingAgent

agent = HouseRentingAgent()
query = "我想在朝阳区租一个一室一厅，预算4000元左右，离地铁近一点"

print("="*60)
print("租房AI Agent 快速演示")
print("="*60)
print(f"\n用户查询: {query}\n")

result = agent.search(query, verbose=False)
report = agent.recommender.format_recommendation_text(result)

print(report)
