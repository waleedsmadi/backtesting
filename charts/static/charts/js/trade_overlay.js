
(() => {
    "use strict";

    const context = window.chartContext;

    if (!context) {
        console.error("Chart context is not available.");
        return;
    }

    const { candleSeries, candles, getCurrentIndex } = context;

    const trades = new Map();

    function render() {
        const currentIndex = getCurrentIndex();
        const markers = [];

        for (const trade of trades.values()) {

            // Entry marker
            if (currentIndex > trade.entryIndex) {
                const isLong = trade.side === "long";

                markers.push({
                    time: candles[trade.entryIndex].time,

                    position: isLong ? "belowBar" : "aboveBar",

                    color: isLong ? "#22c55e" : "#ef4444",

                    shape: isLong ? "arrowUp" : "arrowDown",

                    text: `${trade.id} ENTRY`
                });
            }

            // Exit marker: appears only when replay reaches exit candle.
            if (
                trade.exitIndex !== null &&
                currentIndex > trade.exitIndex
            ) {
                const isLong = trade.side === "long";

                markers.push({
                    time: candles[trade.exitIndex].time,

                    position: isLong ? "aboveBar" : "belowBar",

                    color: "#fbbf24",

                    shape: isLong ? "arrowDown" : "arrowUp",

                    text: `${trade.id} EXIT`
                });
            }
        }

        markers.sort((a, b) => a.time - b.time);

        candleSeries.setMarkers(markers);
    }

    function addTrade(trade) {
        if (!trade || !trade.id) {
            throw new Error("Trade id is required.");
        }

        if (!["long", "short"].includes(trade.side)) {
            throw new Error("Side must be long or short.");
        }

        if (
            !Number.isInteger(trade.entryIndex) ||
            trade.entryIndex < 0 ||
            trade.entryIndex >= candles.length
        ) {
            throw new Error("Invalid entryIndex.");
        }

        if (
            trade.exitIndex !== null &&
            trade.exitIndex !== undefined &&
            (
                !Number.isInteger(trade.exitIndex) ||
                trade.exitIndex <= trade.entryIndex ||
                trade.exitIndex >= candles.length
            )
        ) {
            throw new Error("Invalid exitIndex.");
        }

        trades.set(trade.id, {
            ...trade,
            exitIndex: trade.exitIndex ?? null
        });

        render();
    }

    function setTradeExit(id, exitIndex) {
        const trade = trades.get(id);

        if (!trade) {
            throw new Error("Trade not found.");
        }

        if (
            !Number.isInteger(exitIndex) ||
            exitIndex <= trade.entryIndex ||
            exitIndex >= candles.length
        ) {
            throw new Error("Invalid exitIndex.");
        }

        trade.exitIndex = exitIndex;

        render();
    }

    function removeTrade(id) {
        trades.delete(id);
        render();
    }

    function clearTrades() {
        trades.clear();
        render();
    }

    window.addEventListener("replay:changed", render);

    window.tradeOverlay = {
        addTrade,
        setTradeExit,
        removeTrade,
        clearTrades,
        render,

        getTrades() {
            return Array.from(trades.values());
        }
    };

    render();

})();
