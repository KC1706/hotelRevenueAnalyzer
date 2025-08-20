from typing import List, Dict


def analyze_campaign_performance(data: List[Dict]):
    """
    Analyze campaign performance based on the provided data
    Returns a structured analysis of what's working, what's not, and what needs attention
    """
    search_campaigns = []
    demand_gen_campaigns = []
    display_campaigns = []

    for campaign in data:
        campaign_name = campaign.get("campaign", "").lower()
        if "lead" in campaign_name or "dm" in campaign_name:
            search_campaigns.append(campaign)
        elif "awareness" in campaign_name or "traffic" in campaign_name:
            display_campaigns.append(campaign)
        else:
            demand_gen_campaigns.append(campaign)

    analysis = {
        "search_campaigns": {
            "data": search_campaigns,
            "insights": generate_search_insights(search_campaigns),
        },
        "demand_gen_campaigns": {
            "data": demand_gen_campaigns,
            "insights": generate_demand_gen_insights(demand_gen_campaigns),
        },
        "display_campaigns": {
            "data": display_campaigns,
            "insights": generate_display_insights(display_campaigns),
        },
        "overall_insights": generate_overall_insights(data),
    }

    return analysis


def generate_search_insights(campaigns: List[Dict]):
    if not campaigns:
        return ["No search campaigns found in the data"]

    avg_ctr = sum(c.get("ctr", 0) for c in campaigns) / len(campaigns)
    avg_cpc = sum(c.get("cpc", 0) for c in campaigns) / len(campaigns)
    total_leads = sum(c.get("leads", 0) for c in campaigns)

    insights = []
    if avg_ctr > 1.0:
        insights.append(f"Good CTR of {avg_ctr:.2f}% across search campaigns")
    if total_leads > 0:
        insights.append(f"Generated {total_leads} total leads from search campaigns")
    if avg_cpc > 10:
        insights.append(f"High average CPC of ${avg_cpc:.2f} in search campaigns")

    low_ctr_campaigns = [c for c in campaigns if c.get("ctr", 0) < 0.5]
    if low_ctr_campaigns:
        insights.append(f"{len(low_ctr_campaigns)} search campaigns have CTR below 0.5%")

    return insights if insights else ["No significant insights from search campaigns"]


def generate_demand_gen_insights(campaigns: List[Dict]):
    if not campaigns:
        return ["No demand generation campaigns found in the data"]

    avg_cpc = sum(c.get("cpc", 0) for c in campaigns) / len(campaigns)
    avg_cpm = sum(c.get("cpm", 0) for c in campaigns) / len(campaigns)
    total_clicks = sum(c.get("clicks", 0) for c in campaigns)

    insights = []
    if avg_cpc < 5:
        insights.append(f"Low average CPC of ${avg_cpc:.2f} for demand gen campaigns")
    if total_clicks > 0:
        insights.append(f"Generated {total_clicks} total clicks from demand gen campaigns")
    if avg_cpm > 50:
        insights.append(f"High average CPM of ${avg_cpm:.2f} in demand gen campaigns")

    high_cpc_campaigns = [c for c in campaigns if c.get("cpc", 0) > 10]
    if high_cpc_campaigns:
        insights.append(f"{len(high_cpc_campaigns)} demand gen campaigns have CPC above $10")

    return insights if insights else ["No significant insights from demand gen campaigns"]


def generate_display_insights(campaigns: List[Dict]):
    if not campaigns:
        return ["No display campaigns found in the data"]

    avg_ctr = sum(c.get("ctr", 0) for c in campaigns) / len(campaigns)
    avg_cpm = sum(c.get("cpm", 0) for c in campaigns) / len(campaigns)
    total_impressions = sum(c.get("impressions", 0) for c in campaigns)

    insights = []
    if avg_cpm < 10:
        insights.append(f"Efficient CPM of ${avg_cpm:.2f} for display campaigns")
    if total_impressions > 1000000:
        insights.append(f"Achieved {total_impressions:,} total impressions from display campaigns")
    if avg_ctr < 0.5:
        insights.append(f"Low average CTR of {avg_ctr:.2f}% for display campaigns")

    low_impression_campaigns = [c for c in campaigns if c.get("impressions", 0) < 1000]
    if low_impression_campaigns:
        insights.append(f"{len(low_impression_campaigns)} display campaigns have less than 1,000 impressions")

    return insights if insights else ["No significant insights from display campaigns"]


def generate_overall_insights(campaigns: List[Dict]):
    if not campaigns:
        return ["No campaign data available"]

    total_spend = sum(c.get("spends", 0) for c in campaigns)
    total_leads = sum(c.get("leads", 0) for c in campaigns)
    cpl = total_spend / total_leads if total_leads > 0 else 0

    insights = []
    insights.append(f"Total campaign spend: ${total_spend:,.2f}")
    insights.append(f"Total leads generated: {total_leads}")
    if total_leads > 0:
        insights.append(f"Average cost per lead: ${cpl:.2f}")

    if campaigns:
        top_ctr_campaign = max(campaigns, key=lambda x: x.get("ctr", 0))
        insights.append(
            f"Top performing campaign by CTR: {top_ctr_campaign.get('campaign', 'N/A')} "
            f"({top_ctr_campaign.get('ctr', 0)}%)"
        )

    return insights


