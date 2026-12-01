// Chart.js visualizations for MindCare AI Dashboard & Reports

document.addEventListener("DOMContentLoaded", () => {
    if (typeof Chart === "undefined") return;

    // 1. Dashboard Weekly Trend Chart
    const weeklyCanvas = document.getElementById("weeklyTrendChart");
    if (weeklyCanvas && weeklyCanvas.dataset.chart) {
        const data = JSON.parse(weeklyCanvas.dataset.chart);
        new Chart(weeklyCanvas, {
            type: "line",
            data: {
                labels: data.labels,
                datasets: [{
                    label: "Average Mood Intensity (1-5)",
                    data: data.intensities,
                    borderColor: "#7c6ee4",
                    backgroundColor: "rgba(124, 110, 228, 0.14)",
                    borderWidth: 3,
                    pointBackgroundColor: "#4ea8de",
                    pointRadius: 5,
                    tension: 0.35,
                    spanGaps: true,
                    fill: true,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { min: 1, max: 5, ticks: { stepSize: 1 } },
                },
                plugins: {
                    legend: { display: true },
                },
            },
        });
    }

    // 2. Reports Charts
    const reportsDataEl = document.getElementById("reports-chart-data");
    if (reportsDataEl && reportsDataEl.textContent) {
        const stats = JSON.parse(reportsDataEl.textContent);

        const dailyCtx = document.getElementById("reportsDailyChart");
        if (dailyCtx) {
            new Chart(dailyCtx, {
                type: "line",
                data: {
                    labels: stats.daily_labels.length ? stats.daily_labels : ["No Data"],
                    datasets: [{
                        label: "Daily Avg Mood Intensity",
                        data: stats.daily_avg.length ? stats.daily_avg : [0],
                        borderColor: "#4ea8de",
                        backgroundColor: "rgba(78, 168, 222, 0.15)",
                        borderWidth: 3,
                        tension: 0.3,
                        fill: true,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { min: 0, max: 5, ticks: { stepSize: 1 } } },
                },
            });
        }

        const moodDistCtx = document.getElementById("reportsMoodDistChart");
        if (moodDistCtx) {
            new Chart(moodDistCtx, {
                type: "doughnut",
                data: {
                    labels: stats.mood_labels.length ? stats.mood_labels : ["No Entries Yet"],
                    datasets: [{
                        data: stats.mood_values.length ? stats.mood_values : [1],
                        backgroundColor: [
                            "#2e9e6b", "#4ea8de", "#7c6ee4", "#e07a5f",
                            "#d9534f", "#a78bfa", "#7b8fa1", "#94a3b8",
                        ],
                        borderWidth: 2,
                        borderColor: "#ffffff",
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: "bottom" } },
                },
            });
        }

        const emotionDistCtx = document.getElementById("reportsEmotionDistChart");
        if (emotionDistCtx) {
            new Chart(emotionDistCtx, {
                type: "bar",
                data: {
                    labels: stats.emotion_labels,
                    datasets: [{
                        label: "Journal Entries by Detected Emotion",
                        data: stats.emotion_values,
                        backgroundColor: ["#2e9e6b", "#6366f1", "#ef4444", "#9333ea", "#64748b"],
                        borderRadius: 8,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } },
                },
            });
        }

        const sentimentTrendCtx = document.getElementById("reportsSentimentTrendChart");
        if (sentimentTrendCtx) {
            new Chart(sentimentTrendCtx, {
                type: "line",
                data: {
                    labels: stats.journal_trend_labels.length ? stats.journal_trend_labels : ["No Entries"],
                    datasets: [{
                        label: "Journal Sentiment Polarity (-1 to +1)",
                        data: stats.journal_sentiments.length ? stats.journal_sentiments : [0],
                        borderColor: "#2e9e6b",
                        backgroundColor: "rgba(46, 158, 107, 0.14)",
                        borderWidth: 3,
                        tension: 0.3,
                        fill: true,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { min: -1, max: 1 } },
                },
            });
        }
    }
});
