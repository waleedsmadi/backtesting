
const candles = JSON.parse(
    document.getElementById("candles-data").textContent
);

const chartElement = document.getElementById("chart");

const chart = LightweightCharts.createChart(chartElement, {
    width: chartElement.clientWidth,
    height: 500,

    layout: {
        background: {
            type: "solid",
            color: "#0b1220"
        },
        textColor: "#d1d5db"
    },

    grid: {
        vertLines: {
            color: "#1e293b"
        },
        horzLines: {
            color: "#1e293b"
        }
    },

    rightPriceScale: {
        borderColor: "#334155"
    },

    timeScale: {
        borderColor: "#334155",
        timeVisible: true,
        secondsVisible: false
    },

    crosshair: {
        mode: LightweightCharts.CrosshairMode.Normal
    }
});

const candleSeries = chart.addCandlestickSeries({
    upColor: "#22c55e",
    downColor: "#ef4444",
    borderUpColor: "#22c55e",
    borderDownColor: "#ef4444",
    wickUpColor: "#22c55e",
    wickDownColor: "#ef4444"
});

let currentIndex = 0;
let timer = null;

const elements = {
    status: document.getElementById("status"),
    progress: document.getElementById("progress"),
    play: document.getElementById("play"),
    pause: document.getElementById("pause"),
    next: document.getElementById("next"),
    previous: document.getElementById("previous"),
    reset: document.getElementById("reset"),
    speed: document.getElementById("speed")
};


// ==============================
// CHART INFORMATION
// ==============================

function updateInformation() {
    const candle = candles[currentIndex - 1];

    if (!candle) {
        ["open", "high", "low", "close", "volume"]
            .forEach(id => {
                document.getElementById(id).textContent = "-";
            });

        return;
    }

    document.getElementById("open").textContent = candle.open;
    document.getElementById("high").textContent = candle.high;
    document.getElementById("low").textContent = candle.low;
    document.getElementById("close").textContent = candle.close;
    document.getElementById("volume").textContent = candle.volume;
}


// ==============================
// INTERFACE UPDATE
// ==============================

function updateInterface() {
    elements.progress.value = currentIndex;

    elements.status.textContent =
        `Candle ${currentIndex} / ${candles.length}`;

    elements.next.disabled =
        currentIndex >= candles.length;

    elements.previous.disabled =
        currentIndex <= 0;

    updateInformation();

    // Notify other chart components that replay position changed.
    window.dispatchEvent(
        new Event("replay:changed")
    );
}


// ==============================
// REPLAY CONTROLS
// ==============================

function revealNext() {
    if (currentIndex >= candles.length) {
        pause();
        return false;
    }

    const candle = candles[currentIndex];

    candleSeries.update(candle);

    currentIndex++;

    chart.timeScale().scrollToRealTime();

    updateInterface();

    return true;
}


function previousCandle() {
    pause();

    if (currentIndex <= 0) {
        return;
    }

    currentIndex--;

    candleSeries.setData(
        candles.slice(0, currentIndex)
    );

    chart.timeScale().scrollToRealTime();

    updateInterface();
}


function reset() {
    pause();

    currentIndex = 0;

    candleSeries.setData([]);

    updateInterface();
}


function play() {
    if (timer !== null) {
        return;
    }

    if (currentIndex >= candles.length) {
        return;
    }

    timer = setInterval(() => {
        const success = revealNext();

        if (!success) {
            pause();
        }
    }, Number(elements.speed.value));
}


function pause() {
    if (timer !== null) {
        clearInterval(timer);
        timer = null;
    }
}


// ==============================
// EVENT LISTENERS
// ==============================

elements.speed.addEventListener("change", () => {
    if (timer !== null) {
        pause();
        play();
    }
});

elements.next.addEventListener("click", revealNext);

elements.previous.addEventListener("click", previousCandle);

elements.reset.addEventListener("click", reset);

elements.play.addEventListener("click", play);

elements.pause.addEventListener("click", pause);


elements.progress.addEventListener("input", () => {
    pause();

    currentIndex = Number(elements.progress.value);

    candleSeries.setData(
        candles.slice(0, currentIndex)
    );

    chart.timeScale().scrollToRealTime();

    updateInterface();
});


// ==============================
// RESPONSIVE CHART
// ==============================

window.addEventListener("resize", () => {
    chart.applyOptions({
        width: chartElement.clientWidth
    });
});


// ==============================
// GLOBAL CHART CONTEXT
// Used by other chart components
// ==============================

window.chartContext = {
    chart,
    candleSeries,
    candles,

    getCurrentIndex() {
        return currentIndex;
    }
};


// ==============================
// PUBLIC REPLAY API
// ==============================

window.candleReplay = {
    revealNext,
    previousCandle,
    reset,
    play,
    pause,

    getCurrentIndex() {
        return currentIndex;
    },

    getCandles() {
        return candles;
    }
};


// ==============================
// INITIALIZATION
// ==============================

updateInterface();
