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
                      annotation_text="Simulated 95% VaR", annotation_position="bottom right")
    fig.update_layout(barmode="overlay", title=title,
                      xaxis_title="One-day portfolio return (%)", yaxis_title="Density")
    return fig

def efficient_frontier_chart(frontier, random_ports, assets, points,
                             title="Efficient frontier (long-only, fully invested)"):
    """Random portfolios coloured by Sharpe, the frontier line, individual stocks and key portfolios."""
    fig = go.Figure()
    fig.add_scatter(x=random_ports["Volatility"] * 100, y=random_ports["Return"] * 100,
                    mode="markers", name="Random portfolios", opacity=0.6,
                    marker=dict(size=4, color=random_ports["Sharpe"], colorscale="Viridis",
                                showscale=True, colorbar=dict(title="Sharpe")))
    fig.add_scatter(x=frontier["Volatility"] * 100, y=frontier["Return"] * 100,
                    mode="lines", name="Efficient frontier", line=dict(width=3, color="#d6409f"))
    fig.add_scatter(x=assets["Volatility"] * 100, y=assets["Return"] * 100,
                    mode="markers+text", text=assets.index, textposition="top center",
                    name="Individual stocks", marker=dict(size=10, symbol="diamond"))
    for name, (vol, ret) in points.items():
        fig.add_scatter(x=[vol * 100], y=[ret * 100], mode="markers", name=name,
                        marker=dict(size=16, symbol="star"))
        fig.update_layout(title=title, xaxis_title="Annualised volatility (%)",
                      yaxis_title="Annualised expected return (%)", height=600,
                      legend=dict(orientation="h", y=-0.2))       # legend below the chart, clear of the colour bar
    return fig

def growth_chart(series_dict, title="Growth of 1 unit invested"):
    """One line per series, e.g. the same portfolio for a USD and an INR investor."""
    fig = go.Figure()
    for name, s in series_dict.items():
        fig.add_scatter(x=s.index, y=s.values, mode="lines", name=name)
    fig.update_layout(title=title, xaxis_title="Date", yaxis_title="Value of 1 unit invested",
                      hovermode="x unified")
    return fig


def drawdown_chart(dd, title="Drawdown: fall from the previous peak"):
    """Shaded area showing how far below its peak the portfolio was on each day."""
    fig = go.Figure()
    fig.add_scatter(x=dd.index, y=dd.values * 100, mode="lines", fill="tozeroy",
                    line=dict(color="#d62728"), name="Drawdown")
    fig.update_layout(title=title, xaxis_title="Date", yaxis_title="Drawdown (%)", showlegend=False)
    return fig


def var_histogram(returns, var95, es95, var99, es99,
                  title="Daily portfolio returns with VaR and ES"):
    """Histogram of historical daily returns with VaR and ES marked."""
    fig = go.Figure()
    fig.add_histogram(x=returns * 100, nbinsx=80, marker_color="#636efa", opacity=0.75)
    lines = [(var95, "95% VaR", "orange", "top left"), (es95, "95% ES", "red", "bottom left"),
             (var99, "99% VaR", "orange", "top left"), (es99, "99% ES", "red", "bottom left")]
    for value, label, colour, pos in lines:
        fig.add_vline(x=-value * 100, line_dash="dash", line_color=colour,
                      annotation_text=label, annotation_position=pos)
    fig.update_layout(title=title, xaxis_title="One-day portfolio return (%)",
                      yaxis_title="Number of days", showlegend=False)
    return fig