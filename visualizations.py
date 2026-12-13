"""Reusable Plotly charts - these will be reused in the Streamlit dashboard."""
import plotly.express as px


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