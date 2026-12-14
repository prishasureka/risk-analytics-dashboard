"""Reusable Plotly charts - these will be reused in the Streamlit dashboard."""
import plotly.express as px
import plotly.graph_objects as go


def correlation_heatmap(corr, title="Correlation of daily returns"):
    """Coloured grid of correlations: red = move together, blue = move opposite."""
    fig = px.imshow(
        corr.round(2),                    # show 2 decimals
        text_auto=True,                   # print the number in each cell
        zmin=-1, zmax=1,                  # fix the colour scale to the full -1..+1 range
        color_continuous_scale="RdBu_r",  # red for +1, white for 0, blue for -1
        title=title,
    )
    fig.update_layout(width=650, height=550)
    return fig

def return_distribution_chart(simulated, historical, var_sim=None, var_hist=None,
                              title="One-day portfolio returns: simulated vs historical"):
    """Overlaid histograms of simulated and historical returns, with optional VaR lines."""
    fig = go.Figure()
    fig.add_histogram(x=simulated * 100, name="Simulated (normal model)",
                      histnorm="probability density", opacity=0.55, nbinsx=80)
    fig.add_histogram(x=historical * 100, name="Historical",
                      histnorm="probability density", opacity=0.55, nbinsx=80)
    if var_hist is not None:
        fig.add_vline(x=-var_hist * 100, line_dash="dash",
                      annotation_text="Historical 95% VaR", annotation_position="top left")
    if var_sim is not None:
        fig.add_vline(x=-var_sim * 100, line_dash="dot",
                      annotation_text="Simulated 95% VaR", annotation_position="bottom left")
    fig.update_layout(barmode="overlay", title=title,
                      xaxis_title="One-day portfolio return (%)", yaxis_title="Density")
    return fig