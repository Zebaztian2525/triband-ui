loadAPI(17);
host.setShouldFailOnDeprecatedUse(false);
host.defineController("Triband UI", "Triband UI Meter", "1.0.2", "4e8b2d71-9a3c-4f05-b6e2-7c1a9d3f5b80", "Jan Ekbom");
host.defineMidiPorts(0, 1);

var out;
var last = [-1, -1];

function init() {
    out = host.getMidiOutPort(0);
    var master = host.createMasterTrack(0);
    for (var c = 0; c < 2; c++) {
        (function (ch) {
            master.addVuMeterObserver(128, ch, false, function (v) {
                v = Math.max(0, Math.min(127, v));
                if (v !== last[ch]) {
                    last[ch] = v;
                    out.sendMidi(0xBF, 1 + ch, v);
                }
            });
        })(c);
    }
    println("Triband UI Meter: sending master track level");
}

function flush() {}
function exit() {}
