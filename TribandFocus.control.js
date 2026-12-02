loadAPI(17);
host.setShouldFailOnDeprecatedUse(false);
host.defineController("Triband UI", "Triband UI Focus", "1.0.3", "7d2f9a14-3c6b-4e8a-9b51-2f0c8e6d4a73", "Jan Ekbom");
host.defineMidiPorts(1, 0);

// Which band each Triband UI CC belongs to
var BAND = {};
[32,33,34,20,40,43,46,49,52,55,60,61,73,76,79,66].forEach(function (c) { BAND[c] = "Low"; });
[25,27,28,21,41,44,47,50,53,56,62,63,74,77,80].forEach(function (c) { BAND[c] = "Mid"; });
[35,36,37,22,42,45,48,51,54,57,64,65,75,78,81,67].forEach(function (c) { BAND[c] = "High"; });
var MODE = ["STEREO", "MID", "SIDE"];
var STEP_MS = 80;

var track, master, dev, slot, layers, layerDevs = [];
var current = "", token = 0, busy = false;

function init() {
    host.getMidiInPort(0).setMidiCallback(onMidi);
    track = host.createCursorTrack("FOCUS_TRACK", "Focus", 0, 0, true);
    master = host.createMasterTrack(0);
    dev = track.createCursorDevice("FOCUS_DEVICE", "Focus", 0, CursorDeviceFollowMode.FOLLOW_SELECTION);
    dev.name().markInterested();
    dev.isNested().markInterested();
    dev.isExpanded().markInterested();
    slot = dev.getCursorSlot();
    layers = dev.createLayerBank(2);
    for (var i = 0; i < 2; i++) {
        var d = layers.getItemAt(i).createDeviceBank(1).getItemAt(0);
        d.exists().markInterested();
        layerDevs.push(d);
    }
    println("Triband UI Focus 1.0.3: ready");
}

// Wait until the knob has been still for a moment, then show its Compressor+
function onMidi(status, d1, d2) {
    if ((status & 0xF0) !== 0xB0) return;
    var ch = status & 0x0F;
    if (ch > 2 || !BAND[d1]) return;
    var band = BAND[d1];
    var my = ++token;
    host.scheduleTask(function () {
        if (my !== token || busy || (ch + ":" + band) === current) return;
        navigate(ch, band);
    }, 250);
}

// Open a container and make it show the given slot in the device panel
function show(slotName) {
    return function () {
        dev.isExpanded().set(true);
        slot.selectSlot(slotName);
        return true;
    };
}

function navigate(m, band) {
    busy = true;
    var idx = m === 0 ? 0 : 1;
    var steps = [
        ["master", function () { track.selectChannel(master); master.selectInEditor(); return true; }],
        ["top level", function () { if (dev.isNested().get()) { dev.selectParent(); return false; } return true; }],
        ["first device", function () { dev.selectFirst(); return true; }],
        ["find Chain", function () { var n = dev.name().get(); if (n === "Chain" || n === "Triband") return true; dev.selectNext(); return false; }],
        ["show CHAIN", show("CHAIN")],
        ["into CHAIN", function () { dev.selectFirstInSlot("CHAIN"); return true; }],
        ["find FX Selector", function () { if (dev.name().get() === "FX Selector") return true; dev.selectNext(); return false; }],
        ["show layer", function () { dev.isExpanded().set(true); layers.getItemAt(idx).selectInEditor(); return true; }],
        ["into layer", function () {
            if (dev.name().get() !== "FX Selector") return true;
            dev.selectDevice(layerDevs[idx]);
            return false;
        }]
    ];
    if (m > 0) {
        var side = m === 1 ? "Mid" : "Side";
        steps.push(["show " + side, show(side)]);
        steps.push(["into " + side, function () { dev.selectFirstInSlot(side); return true; }]);
    }
    steps.push(["show " + band, show(band)]);
    steps.push(["into " + band, function () { dev.selectFirstInSlot(band); return true; }]);

    var i = 0, tries = 0;
    function next() {
        if (i >= steps.length) {
            dev.selectInEditor();
            println("Showing: " + MODE[m] + " " + band + " (" + dev.name().get() + ")");
            current = m + ":" + band;
            busy = false;
            return;
        }
        if (steps[i][1]()) { i++; tries = 0; }
        else if (++tries > 12) {
            println("Stuck at: " + steps[i][0] + " (current device: " + dev.name().get() + ")");
            current = "";
            busy = false;
            return;
        }
        host.scheduleTask(next, STEP_MS);
    }
    next();
}

function flush() {}
function exit() {}
