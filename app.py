"""EduInsights: an interactive dashboard for planning academic support.
Run with:  streamlit run app.py
"""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import metrics as m

st.set_page_config(page_title="EduInsights", page_icon="📘", layout="wide")
st.html("<style>.block-container{padding-top:2.2rem;padding-bottom:1rem}</style>")
COLOUR = {"Mathematics": "#2347B5", "Portuguese": "#9B72E0"}
INK, GREY = "#10223E", "#43536C"


@st.cache_data
def data():
    return m.load()


# ---------- Filters (shared by every page) ----------
DEFAULTS = {"subject": "All subjects", "school": "Both schools", "study": "All bands",
            "support": "All records", "sex": "All records", "zeros": False}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset():
    st.session_state.update(DEFAULTS)


# ---------- Chart helpers ----------
def style(fig, height=330, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=36, b=10), paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(size=14, color=INK), showlegend=legend,
                      legend=dict(orientation="h", y=1.14, x=0, traceorder="normal", itemsizing="constant"), bargap=.25)
    fig.update_xaxes(gridcolor="#E6ECF6", zeroline=False)
    fig.update_yaxes(gridcolor="#E6ECF6", zeroline=False)
    return fig


def panel(title, note, fig, key):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(note)
        st.plotly_chart(fig, key="chart_" + key, config={"displayModeBar": False})


def shown(d):
    return [s for s in m.SUBJECTS if (d.subject == s).any()]


def header(title, question, d):
    st.title(title)
    st.markdown(question)
    s = m.summary(d)
    if s["records"] == 0:
        st.warning("No records match these filters. Change a filter or select Reset filters.")
        st.stop()
    cards = [("Subject records", f"{s['records']:,}"), ("Average grade / 20", f"{s['mean']:.2f}"),
             ("Scored below 10", f"{s['low']:,}"), ("Share below 10", f"{s['low_rate']:.1%}"),
             ("Average absences", f"{s['absences']:.2f}"), ("Final vs first grade", f"{s['change']:+.2f}")]
    for column, (label, value) in zip(st.columns(6), cards):
        column.metric(label, value, border=True)
    return s


# ---------- Pages ----------
def overview():
    d = current
    header("Performance overview", "How do final grades compare across subjects and schools?", d)
    left, right = st.columns([3, 2])
    fig = go.Figure()
    for s in shown(d):
        g = d[d.subject == s].G3
        share = g.value_counts(normalize=True).reindex(range(21), fill_value=0)
        fig.add_bar(x=share.index, y=share.values, name=f"{s} (n = {len(g)})", marker_color=COLOUR[s],
                    hovertemplate="Grade %{x}: %{y:.1%}<extra>" + s + "</extra>")
    fig.add_vline(x=9.5, line_dash="dash", line_color=INK, annotation_text="Below 10",
                  annotation_position="top left")
    fig.update_xaxes(title="Final grade (G3)", dtick=5)
    fig.update_yaxes(title="Share of records", tickformat=".0%")
    with left:
        panel("Final grade distribution", "Histogram: share within each subject, one bar per grade",
              style(fig), "hist")
    fig = go.Figure()
    for s in shown(d):
        g = d[d.subject == s].groupby("school").G3.agg(["mean", "size"])
        fig.add_bar(x=g.index, y=g["mean"], name=s, marker_color=COLOUR[s], text=g["mean"].map("{:.2f}".format),
                    textposition="outside", customdata=g["size"],
                    hovertemplate="%{x}: %{y:.2f} (n = %{customdata})<extra>" + s + "</extra>")
    fig.update_xaxes(title="School")
    fig.update_yaxes(title="Average final grade", range=[0, 20])
    with right:
        panel("School comparison", "Bar chart: average final grade out of 20", style(fig), "school")
    top = m.by_group(d).iloc[0]
    if top["Below 10"]:
        st.info(f"**Planning point:** {top.Subject} at {top.School} has the most low grades in this view: "
                f"{top['Below 10']} of {int(d.low.sum())}. Its rate is {top.Rate:.1%} of {top.Records} records.")


def progress():
    d = current
    header("Grade progress", "How did grades change from the first period to the final grade?", d)
    left, right = st.columns(2)
    fig = go.Figure()
    means = d.groupby("subject")[["G1", "G2", "G3"]].mean()
    for s in shown(d):
        y = means.loc[s]
        fig.add_scatter(x=["First period", "Second period", "Final"], y=y, name=s, mode="lines+markers+text",
                        text=y.map("{:.2f}".format), textposition="top center",
                        line=dict(color=COLOUR[s], width=3), marker_size=10,
                        hovertemplate="%{x}: %{y:.2f}<extra>" + s + "</extra>")
    fig.update_yaxes(title="Average grade (zoomed)", range=[means.min().min() - .4, means.max().max() + .4])
    with left:
        panel("Average grade by period", "Line chart. " + (
            "Zero final grades are left out." if st.session_state.zeros
            else "Includes zero final grades. Use the sidebar switch to see their effect."), style(fig), "line")
    fig = go.Figure()
    for label, colour, text, test in [("Improved", "#0F766E", "white", lambda c: c > 0),
                                      ("Unchanged", "#94A3B8", INK, lambda c: c == 0),
                                      ("Declined", "#BE3455", "white", lambda c: c < 0)]:
        share = [test(d[d.subject == s].change).mean() for s in shown(d)]
        fig.add_bar(y=shown(d), x=share, name=label, orientation="h", marker_color=colour,
                    text=[f"{v:.1%}" for v in share], textposition="inside", insidetextanchor="middle",
                    textfont_color=text, hovertemplate="%{y}: %{x:.1%}<extra>" + label + "</extra>")
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Share of records", tickformat=".0%", range=[0, 1])
    with right:
        panel("First to final grade", "Stacked bars: share that improved, stayed level or declined",
              style(fig), "change")
    fig = go.Figure()
    for s in shown(d):
        g = d[d.subject == s]
        fig.add_box(x=g.failures, y=g.G3, name=s, marker_color=COLOUR[s], boxpoints="outliers")
    fig.update_layout(boxmode="group")
    fig.update_xaxes(title="Previous failure code", dtick=1)
    fig.update_yaxes(title="Final grade")
    panel("Final grade by previous failures", "Box plot: the line in each box is the median. "
          "Codes 2 and 3 are small groups.", style(fig), "box")


def factors():
    d = current
    header("Learning factors", "How do study time, absences and family education relate to grades?", d)
    left, right = st.columns(2)
    fig = go.Figure()
    for s in shown(d):
        g = d[d.subject == s].groupby("studytime").G3.agg(["mean", "size"]).reindex(m.STUDY)
        fig.add_bar(x=list(m.STUDY.values()), y=g["mean"], name=s, marker_color=COLOUR[s],
                    text=["" if pd.isna(v) else f"{v:.1f}" for v in g["mean"]], textposition="outside",
                    customdata=g["size"].fillna(0),
                    hovertemplate="%{x}: %{y:.2f} (n = %{customdata:.0f})<extra>" + s + "</extra>")
    fig.update_xaxes(title="Weekly study time")
    fig.update_yaxes(title="Average final grade", range=[0, 20])
    with left:
        panel("Weekly study time", "Bar chart: average final grade in each study band", style(fig), "study")
    fig = go.Figure()
    for s in shown(d):
        g = d[d.subject == s].groupby(["absences", "G3"]).size().reset_index(name="n")
        fig.add_scatter(x=g.absences, y=g.G3, mode="markers", name=s, customdata=g.n,
                        marker=dict(color=COLOUR[s], opacity=.55, size=g.n, sizemode="area",
                                    sizeref=.09, sizemin=4),
                        hovertemplate="%{x} absences, grade %{y}: %{customdata} records<extra>" + s + "</extra>")
    fig.update_xaxes(title="Number of absences")
    fig.update_yaxes(title="Final grade")
    with right:
        panel("Absences and final grades", "Scatter plot: larger dots show more records", style(fig), "scatter")
    names = shown(d)
    fig = make_subplots(1, len(names), subplot_titles=names, horizontal_spacing=.08)
    for i, s in enumerate(names, 1):
        g = d[d.subject == s].groupby(["Medu", "Fedu"]).G3.agg(["mean", "size"])
        mean = g["mean"].where(g["size"] >= 5).unstack().reindex(index=range(5), columns=range(5))
        size = g["size"].unstack().reindex(index=range(5), columns=range(5)).fillna(0)
        text = [["" if pd.isna(v) else f"{v:.1f}" for v in row] for row in mean.values]
        fig.add_heatmap(z=mean.values, text=text, texttemplate="%{text}", customdata=size.values,
                        colorscale="Blues", zmin=6, zmax=16, row=1, col=i, showscale=i == len(names),
                        colorbar_title="Mean", hoverongaps=False,
                        hovertemplate="Mother %{y}, father %{x}: %{z:.1f} (n = %{customdata:.0f})<extra></extra>")
    fig.update_xaxes(title="Father’s education code", dtick=1)
    fig.update_yaxes(title="Mother’s education code", dtick=1)
    panel("Parental education", "Heatmap: average final grade. 0 none, 1 primary, 2 grades 5–9, 3 secondary, "
          "4 higher. Groups under five records are hidden.", style(fig, 380, legend=False), "heat")


def support():
    d = current
    header("Support planning", "Which groups need the most follow-up?", d)
    t = m.by_group(d)
    label = t.School + " " + t.Subject
    colours = t.Subject.map(COLOUR)
    left, right = st.columns(2)
    fig = go.Figure(go.Bar(y=label, x=t["Below 10"], orientation="h", marker_color=colours, text=t["Below 10"],
                           textposition="outside", hovertemplate="%{y}: %{x} low grades<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Records below 10", range=[0, max(1, t["Below 10"].max()) * 1.15])
    with left:
        panel("Workload", "Use the count to plan staff time", style(fig, 300, legend=False), "count")
    fig = go.Figure(go.Bar(y=label, x=t.Rate, orientation="h", marker_color=colours,
                           text=[f"{r:.1%} of {n}" for r, n in zip(t.Rate, t.Records)], textposition="outside",
                           hovertemplate="%{y}: %{x:.1%}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Share below 10", tickformat=".0%", range=[0, max(.05, t.Rate.max()) * 1.4])
    with right:
        panel("Rate", "Use the rate to see where low grades are common", style(fig, 300, legend=False), "rate")
    st.dataframe(t.assign(Rate=t.Rate * 100), hide_index=True,
                 column_config={"Rate": st.column_config.NumberColumn("Rate below 10", format="%.1f%%")})
    low = d[d.low]
    if len(low):
        st.info(f"**Planning point:** {int((low.change >= 0).sum())} of {len(low)} low grades had not declined, "
                f"and {int((low.failures == 0).sum())} had no previous failure. These groups can overlap.")
    st.download_button("Download this table (CSV)", t.to_csv(index=False).encode("utf-8-sig"),
                       "eduinsights_support.csv", "text/csv")


def warning():
    d = current
    header("Early warning", "Which simple sign would have found the most low final grades?", d)
    if not d.low.any():
        st.success("No final grades below 10 in this view.")
        return
    t = m.signs(d)
    fig = go.Figure()
    fig.add_bar(y=t["Warning sign"], x=t.Found, name="Found", orientation="h", marker_color=INK,
                text=[f"{f} ({s:.1%})" for f, s in zip(t.Found, t["Share found"])], textposition="inside",
                textfont_color="white", hovertemplate="%{y}: %{x} found<extra></extra>")
    fig.add_bar(y=t["Warning sign"], x=t.Missed, name="Missed", orientation="h", marker_color="#D5DEEC",
                text=t.Missed, textposition="inside", textfont_color=INK,
                hovertemplate="%{y}: %{x} missed<extra></extra>")
    fig.update_layout(barmode="stack")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Records with a final grade below 10")
    panel("Low final grades found by each sign", "Signs overlap, so do not add their counts",
          style(fig, 320), "signs")
    percent = st.column_config.NumberColumn(format="%.1f%%")
    shares = ["Share found", "Flagged that ended low"]
    st.dataframe(t.assign(**{c: t[c] * 100 for c in shares}), hide_index=True,
                 column_config={c: percent for c in shares})
    st.info("**Use with care:** a sign should start a conversation with a learner, not label them. "
            "These results describe past records and are not a prediction for an individual.")


# ---------- Layout ----------
pages = st.navigation([st.Page(overview, title="Overview", icon=":material/dashboard:", default=True),
                       st.Page(progress, title="Grade progress", icon=":material/trending_up:"),
                       st.Page(factors, title="Learning factors", icon=":material/tune:"),
                       st.Page(support, title="Support planning", icon=":material/groups:"),
                       st.Page(warning, title="Early warning", icon=":material/notifications:")])
with st.sidebar:
    st.subheader("Filters")
    st.selectbox("Subject", ["All subjects", *m.SUBJECTS], key="subject")
    st.selectbox("School", ["Both schools", *m.SCHOOLS.values()], key="school")
    st.selectbox("Weekly study time", ["All bands", *m.STUDY.values()], key="study")
    st.selectbox("School support", ["All records", "yes", "no"], key="support")
    st.selectbox("Recorded sex", ["All records", "F", "M"], key="sex")
    st.toggle("Leave out zero final grades", key="zeros",
              help="53 records have a final grade of zero. The dataset does not explain why.")
    st.button("Reset filters", on_click=reset, width="stretch")
    st.caption("Data: Cortez (2008), UCI Student Performance, CC BY 4.0. One learner can appear in both "
               "subjects. The benchmark of 10 out of 20 is a project choice.")


def pick(key, options):
    return next((code for code, label in options.items() if label == st.session_state[key]), None)


current = m.select(data(), pick("subject", {s: s for s in m.SUBJECTS}), pick("school", m.SCHOOLS),
                   pick("study", m.STUDY), pick("support", {"yes": "yes", "no": "no"}),
                   pick("sex", {"F": "F", "M": "M"}), st.session_state.zeros)
pages.run()
