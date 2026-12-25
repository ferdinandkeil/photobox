// Decoration of a style on the start screen (own drawings), behind the content. Positions
// relative to the screen; they keep the middle free for the title.
import QtQuick 2.15

Canvas {
    id: deco
    property string kind: "none"
    property bool dark: false  // dark start screen: light snow instead of grey
    anchors.fill: parent
    onKindChanged: requestPaint()
    onDarkChanged: requestPaint()
    onWidthChanged: requestPaint()

    // deterministic pseudo random numbers, the same picture every time
    property real seed: 1
    function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280 }

    function star4(ctx, x, y, r, col) {
        ctx.beginPath()
        ctx.moveTo(x, y - r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.quadraticCurveTo(x, y, x, y + r)
        ctx.quadraticCurveTo(x, y, x - r, y); ctx.quadraticCurveTo(x, y, x, y - r)
        ctx.fillStyle = col; ctx.fill()
    }
    function star5(ctx, x, y, r, col) {
        ctx.beginPath()
        for (var i = 0; i < 10; ++i) {
            var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r
            ctx.lineTo(x + rr * Math.cos(a), y + rr * Math.sin(a))
        }
        ctx.closePath(); ctx.fillStyle = col; ctx.fill()
    }
    function leaf(ctx, x, y, len, ang, col) {
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
        ctx.beginPath(); ctx.moveTo(0, 0)
        ctx.quadraticCurveTo(len * 0.5, -len * 0.35, len, 0); ctx.quadraticCurveTo(len * 0.5, len * 0.35, 0, 0)
        ctx.fillStyle = col; ctx.fill(); ctx.restore()
    }
    function garland(ctx, x0, y0, dir) {
        // a curved twig with leaves from a top corner
        ctx.beginPath(); ctx.moveTo(x0, y0)
        ctx.bezierCurveTo(x0 + dir * 120, y0 + 60, x0 + dir * 200, y0 + 160, x0 + dir * 330, y0 + 170)
        ctx.strokeStyle = "#8a9a7b"; ctx.lineWidth = 4; ctx.stroke()
        for (var i = 1; i < 12; ++i) {
            var p = i / 12, x = x0 + dir * (330 * p), y = y0 + 170 * Math.sin(p * Math.PI / 2) * (0.6 + 0.4 * p)
            leaf(ctx, x, y, 44, (dir > 0 ? -0.9 : Math.PI + 0.9) + (i % 2 ? 0 : 1.6) * (dir > 0 ? 1 : -1),
                 i % 3 ? "#9fb08f" : "#c7d3b8")
        }
        for (var k = 0; k < 4; ++k) {  // small gold dots
            ctx.beginPath(); ctx.arc(x0 + dir * (60 + k * 80), y0 + 30 + k * 40, 6, 0, 2 * Math.PI)
            ctx.fillStyle = "#c9ad6b"; ctx.fill()
        }
    }
    function balloon(ctx, x, y, r, col) {
        ctx.beginPath(); ctx.moveTo(x, y + r * 1.2)
        ctx.bezierCurveTo(x + 20, y + r * 1.8, x - 20, y + r * 2.4, x + 10, y + r * 3.2)
        ctx.strokeStyle = "#b0b3c2"; ctx.lineWidth = 3; ctx.stroke()
        ctx.beginPath(); ctx.ellipse(x - r, y - r * 1.2, 2 * r, 2.4 * r)
        ctx.fillStyle = col; ctx.fill()
        ctx.beginPath(); ctx.moveTo(x - 10, y + r * 1.25); ctx.lineTo(x + 10, y + r * 1.25); ctx.lineTo(x, y + r * 1.1)
        ctx.closePath(); ctx.fill()
        ctx.beginPath(); ctx.ellipse(x - r * 0.55, y - r * 0.8, r * 0.35, r * 0.6)
        ctx.fillStyle = "rgba(255,255,255,0.45)"; ctx.fill()
    }

    // Baby things (style "babyparty"), drawn around (x, y) with size s.
    // A footprint as seen from above: the big toe is on the inside, so the drawn shape (big toe
    // left) is a right foot; `leftFoot` mirrors it.
    function footprint(ctx, x, y, s, ang, col, leftFoot) {
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang); if (leftFoot) ctx.scale(-1, 1)
        ctx.fillStyle = col
        ctx.beginPath(); ctx.ellipse(-s * 0.32, -s * 0.5, s * 0.64, s * 1.0); ctx.fill()  // sole
        var toes = [[-0.30, -0.66, 0.15], [-0.08, -0.74, 0.12], [0.1, -0.72, 0.11],
                    [0.25, -0.64, 0.1], [0.36, -0.52, 0.09]]
        for (var t = 0; t < toes.length; ++t) {
            var r = toes[t][2] * s
            ctx.beginPath(); ctx.arc(toes[t][0] * s, toes[t][1] * s, r, 0, 2 * Math.PI); ctx.fill()
        }
        ctx.restore()
    }
    function onesie(ctx, x, y, s, col) {
        ctx.save(); ctx.translate(x, y); ctx.fillStyle = col
        ctx.beginPath()
        ctx.moveTo(-0.25 * s, 0); ctx.lineTo(-0.55 * s, 0.12 * s); ctx.lineTo(-0.48 * s, 0.38 * s)
        ctx.lineTo(-0.3 * s, 0.32 * s); ctx.lineTo(-0.3 * s, 0.8 * s)
        ctx.quadraticCurveTo(-0.15 * s, 1.0 * s, -0.08 * s, 1.02 * s); ctx.lineTo(0.08 * s, 1.02 * s)
        ctx.quadraticCurveTo(0.15 * s, 1.0 * s, 0.3 * s, 0.8 * s); ctx.lineTo(0.3 * s, 0.32 * s)
        ctx.lineTo(0.48 * s, 0.38 * s); ctx.lineTo(0.55 * s, 0.12 * s); ctx.lineTo(0.25 * s, 0)
        ctx.quadraticCurveTo(0, 0.14 * s, -0.25 * s, 0); ctx.closePath(); ctx.fill()
        ctx.fillStyle = "rgba(255,255,255,0.7)"  // little heart on the chest
        ctx.beginPath(); ctx.arc(-0.05 * s, 0.42 * s, 0.06 * s, 0, 2 * Math.PI)
        ctx.arc(0.05 * s, 0.42 * s, 0.06 * s, 0, 2 * Math.PI); ctx.fill()
        ctx.beginPath(); ctx.moveTo(-0.105 * s, 0.44 * s); ctx.lineTo(0, 0.56 * s); ctx.lineTo(0.105 * s, 0.44 * s); ctx.fill()
        ctx.restore()
    }
    function sock(ctx, x, y, s, col) {
        ctx.save(); ctx.translate(x, y); ctx.fillStyle = col
        ctx.beginPath(); ctx.moveTo(-0.14 * s, 0); ctx.lineTo(0.14 * s, 0); ctx.lineTo(0.14 * s, 0.5 * s)
        ctx.quadraticCurveTo(0.14 * s, 0.62 * s, 0.3 * s, 0.64 * s)
        ctx.quadraticCurveTo(0.42 * s, 0.68 * s, 0.38 * s, 0.8 * s)
        ctx.quadraticCurveTo(0.32 * s, 0.9 * s, 0.1 * s, 0.86 * s)
        ctx.quadraticCurveTo(-0.14 * s, 0.8 * s, -0.14 * s, 0.6 * s); ctx.closePath(); ctx.fill()
        ctx.fillStyle = "rgba(255,255,255,0.6)"; ctx.fillRect(-0.14 * s, 0.06 * s, 0.28 * s, 0.07 * s)
        ctx.restore()
    }
    function bottle(ctx, x, y, s) {
        ctx.save(); ctx.translate(x, y)
        ctx.fillStyle = "#e9b9a4"; ctx.beginPath(); ctx.ellipse(-0.07 * s, 0, 0.14 * s, 0.2 * s); ctx.fill()  // teat
        ctx.fillStyle = "#f3d98b"; ctx.fillRect(-0.15 * s, 0.14 * s, 0.3 * s, 0.1 * s)  // ring
        ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.strokeStyle = "#9fc9b5"; ctx.lineWidth = Math.max(2, s * 0.03)
        ctx.beginPath(); ctx.moveTo(-0.13 * s, 0.24 * s); ctx.lineTo(0.13 * s, 0.24 * s)
        ctx.lineTo(0.13 * s, 0.84 * s); ctx.quadraticCurveTo(0.13 * s, 0.9 * s, 0.07 * s, 0.9 * s)
        ctx.lineTo(-0.07 * s, 0.9 * s); ctx.quadraticCurveTo(-0.13 * s, 0.9 * s, -0.13 * s, 0.84 * s)
        ctx.closePath(); ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#fdf3d9"; ctx.fillRect(-0.11 * s, 0.56 * s, 0.22 * s, 0.32 * s)  // milk
        ctx.restore()
    }
    function pacifier(ctx, x, y, s) {
        ctx.save(); ctx.translate(x, y)
        ctx.strokeStyle = "#f3d98b"; ctx.lineWidth = s * 0.07
        ctx.beginPath(); ctx.arc(0, 0.14 * s, 0.14 * s, 0, 2 * Math.PI); ctx.stroke()  // ring
        ctx.fillStyle = "#7fb59c"
        ctx.beginPath(); ctx.ellipse(-0.34 * s, 0.28 * s, 0.68 * s, 0.3 * s); ctx.fill()  // shield
        ctx.fillStyle = "#e9b9a4"
        ctx.beginPath(); ctx.ellipse(-0.1 * s, 0.52 * s, 0.2 * s, 0.3 * s); ctx.fill()  // teat
        ctx.restore()
    }
    function rattle(ctx, x, y, s) {
        ctx.save(); ctx.translate(x, y)
        ctx.strokeStyle = "#e8d5b5"; ctx.lineWidth = s * 0.1; ctx.lineCap = "round"
        ctx.beginPath(); ctx.moveTo(0, 0.4 * s); ctx.lineTo(0, 0.85 * s); ctx.stroke()  // handle
        ctx.beginPath(); ctx.arc(0, 0.95 * s, 0.1 * s, 0, 2 * Math.PI); ctx.fillStyle = "#e8d5b5"; ctx.fill()
        ctx.beginPath(); ctx.arc(0, 0.2 * s, 0.24 * s, 0, 2 * Math.PI); ctx.fillStyle = "#f3d98b"; ctx.fill()
        ctx.fillStyle = "#ffffff"
        for (var k = 0; k < 3; ++k) {
            ctx.beginPath(); ctx.arc(-0.1 * s + k * 0.1 * s, 0.2 * s + (k % 2 ? -0.08 : 0.06) * s,
                                     0.035 * s, 0, 2 * Math.PI); ctx.fill()
        }
        ctx.restore()
    }

    onPaint: {
        var ctx = getContext("2d"), W = width, H = height
        ctx.reset(); seed = 7
        if (kind === "disco") {
            // dance floor: glowing tiles above the button bar
            var cols = ["#f07f1d", "#f9c74f", "#e85d75", "#9b5de5", "#f9844a", "#43aa8b"]
            for (var row = 0; row < 2; ++row)
                for (var c = 0; c < 16; ++c) {
                    ctx.fillStyle = cols[(c + row * 3) % cols.length]
                    ctx.globalAlpha = 0.28 + 0.2 * ((c + row) % 2)
                    ctx.fillRect(c * W / 16 + 3, H - 300 + row * 82, W / 16 - 6, 76)
                }
            ctx.globalAlpha = 1
            // 70s stripes in the top left corner
            var stripes = ["#4a2511", "#a0522d", "#f07f1d", "#f9c74f"]
            for (var s = 0; s < 4; ++s) {
                ctx.beginPath(); ctx.arc(0, 0, 260 - s * 34, 0, Math.PI / 2)
                ctx.strokeStyle = stripes[s]; ctx.lineWidth = 28; ctx.stroke()
            }
            // disco ball hanging top right
            var bx = W - 170, by = 190, br = 120
            ctx.beginPath(); ctx.moveTo(bx, 0); ctx.lineTo(bx, by - br); ctx.strokeStyle = "#8a5a3b"; ctx.lineWidth = 4; ctx.stroke()
            ctx.save(); ctx.beginPath(); ctx.arc(bx, by, br, 0, 2 * Math.PI); ctx.clip()
            var g = ctx.createRadialGradient(bx - 40, by - 40, 10, bx, by, br)
            g.addColorStop(0, "#ffffff"); g.addColorStop(1, "#9a9aa6")
            ctx.fillStyle = g; ctx.fillRect(bx - br, by - br, 2 * br, 2 * br)
            for (var yy = -br; yy < br; yy += 20)
                for (var xx = -br; xx < br; xx += 20) {
                    var shade = 160 + Math.floor(rnd() * 95)
                    ctx.fillStyle = "rgb(" + shade + "," + shade + "," + (shade + 10 > 255 ? 255 : shade + 10) + ")"
                    ctx.fillRect(bx + xx + 1, by + yy + 1, 18, 18)
                }
            ctx.restore()
            ctx.beginPath(); ctx.arc(bx, by, br, 0, 2 * Math.PI); ctx.strokeStyle = "#7a7a86"; ctx.lineWidth = 3; ctx.stroke()
            for (var k = 0; k < 9; ++k)
                star4(ctx, bx - 260 + rnd() * 330, by - 120 + rnd() * 330, 12 + rnd() * 18, k % 2 ? "#f9c74f" : "#f07f1d")
        } else if (kind === "wedding") {
            garland(ctx, 0, 0, 1)
            garland(ctx, W, 0, -1)
            // two interlocked rings
            ctx.lineWidth = 7; ctx.strokeStyle = "#c9ad6b"
            ctx.beginPath(); ctx.arc(W / 2 - 22, 120, 34, 0, 2 * Math.PI); ctx.stroke()
            ctx.beginPath(); ctx.arc(W / 2 + 22, 120, 34, 0, 2 * Math.PI); ctx.stroke()
        } else if (kind === "birthday") {
            var conf = ["#ff5d8f", "#7b5cff", "#ffc43d", "#1fc8a3", "#3da5ff"]
            for (var i = 0; i < 70; ++i) {
                var x = rnd() * W, y = rnd() * (H - 140)
                if (x > W * 0.2 && x < W * 0.8 && y > H * 0.2 && y < H * 0.75) continue
                ctx.save(); ctx.translate(x, y); ctx.rotate(rnd() * 6.3)
                ctx.fillStyle = conf[i % conf.length]
                if (i % 3) ctx.fillRect(-9, -4, 18, 8); else { ctx.beginPath(); ctx.arc(0, 0, 7, 0, 6.3); ctx.fill() }
                ctx.restore()
            }
            balloon(ctx, 90, 200, 56, "#ff5d8f"); balloon(ctx, 185, 270, 44, "#ffc43d")
            balloon(ctx, W - 95, 200, 56, "#7b5cff"); balloon(ctx, W - 190, 270, 44, "#1fc8a3")
        } else if (kind === "christmas") {
            // snowflakes all over the edges
            var flake = dark ? "#e8f1f8" : "#b8c9d6"
            for (var f = 0; f < 34; ++f) {
                var fx = rnd() * W, fy = rnd() * (H - 140), fr = 8 + rnd() * 16
                if (fx > W * 0.22 && fx < W * 0.78 && fy > H * 0.25 && fy < H * 0.72) continue
                ctx.save(); ctx.translate(fx, fy); ctx.rotate(rnd())
                ctx.strokeStyle = flake; ctx.lineWidth = 3; ctx.lineCap = "round"
                for (var arm = 0; arm < 6; ++arm) {
                    ctx.rotate(Math.PI / 3)
                    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, fr)
                    ctx.moveTo(0, fr * 0.55); ctx.lineTo(fr * 0.25, fr * 0.8)
                    ctx.moveTo(0, fr * 0.55); ctx.lineTo(-fr * 0.25, fr * 0.8)
                    ctx.stroke()
                }
                ctx.restore()
            }
            // fir branch along the top left with baubles
            function needles(x0, y0, x1, y1) {
                var n = 26
                for (var k = 0; k < n; ++k) {
                    var p = k / n, x = x0 + (x1 - x0) * p, y = y0 + (y1 - y0) * p
                    leaf(ctx, x, y, 46 - 20 * p, -0.6 + (k % 2 ? 0 : 1.9), k % 3 ? "#1f6f43" : "#2e8b57")
                }
            }
            needles(-20, 40, 420, 120)
            needles(W + 20, 40, W - 420, 120)
            var baubles = [[150, 95, "#b3202a"], [300, 118, "#d4a537"], [W - 150, 95, "#d4a537"],
                           [W - 300, 118, "#b3202a"]]
            for (var bb = 0; bb < baubles.length; ++bb) {
                var bx2 = baubles[bb][0], by2 = baubles[bb][1] + 70
                ctx.beginPath(); ctx.moveTo(bx2, baubles[bb][1]); ctx.lineTo(bx2, by2 - 30)
                ctx.strokeStyle = "#d4a537"; ctx.lineWidth = 2; ctx.stroke()
                ctx.fillStyle = "#d4a537"; ctx.fillRect(bx2 - 7, by2 - 34, 14, 10)
                ctx.beginPath(); ctx.arc(bx2, by2, 28, 0, 2 * Math.PI)
                ctx.fillStyle = baubles[bb][2]; ctx.fill()
                ctx.beginPath(); ctx.arc(bx2 - 9, by2 - 9, 8, 0, 2 * Math.PI)
                ctx.fillStyle = "rgba(255,255,255,0.5)"; ctx.fill()
            }
            star5(ctx, 90, H * 0.55, 26, "#d4a537"); star5(ctx, W - 90, H * 0.6, 22, "#d4a537")
        } else if (kind === "baby") {
            // clothesline along the top with baby things, footprints walking up the sides
            var sag = 70, y0 = 50
            function lineY(x) { var p = x / W; return y0 + sag * 4 * p * (1 - p) }
            ctx.beginPath(); ctx.moveTo(0, y0)
            ctx.quadraticCurveTo(W / 2, y0 + 2 * sag, W, y0)
            ctx.strokeStyle = dark ? "#8fa39a" : "#b9a88c"; ctx.lineWidth = 3; ctx.stroke()
            // the middle stays free for the title
            var things = [[0.07, "onesie", "#a8d5bf"], [0.17, "sock", "#f3d98b"], [0.26, "pacifier"],
                          [0.35, "bottle"], [0.65, "rattle"], [0.74, "sock", "#e8d5b5"],
                          [0.86, "onesie", "#f3d98b"]]
            for (var th = 0; th < things.length; ++th) {
                var tx = things[th][0] * W, ty = lineY(tx)
                if (things[th][1] === "onesie") onesie(ctx, tx, ty, 120, things[th][2])
                else if (things[th][1] === "sock") sock(ctx, tx, ty, 90, things[th][2])
                else if (things[th][1] === "pacifier") pacifier(ctx, tx, ty + 6, 80)
                else if (things[th][1] === "bottle") bottle(ctx, tx, ty + 6, 120)
                else rattle(ctx, tx, ty + 4, 110)
                ctx.fillStyle = dark ? "#c4cfc8" : "#c9a77c"  // clothespin
                ctx.fillRect(tx - 5, ty - 12, 10, 22)
            }
            var foot = dark ? "rgba(168,213,191,0.45)" : "rgba(127,181,156,0.45)"
            // two trails walking up, below the title and beside the text; left and right foot
            // alternate, each on its side of the trail
            for (var st = 0; st < 4; ++st) {
                var fy2 = H - 170 - st * 85, odd = st % 2 === 1
                footprint(ctx, 80 + st * 26 + (odd ? 0 : 46), fy2, 30, 0.25, foot, odd)
                footprint(ctx, W - 80 - st * 26 - (odd ? 0 : 46), fy2, 30, -0.25, foot, !odd)
            }
        } else if (kind === "rock") {
            // checkerboard bands
            var sq = 40
            for (var b = 0; b < 2; ++b)
                for (var cx = 0; cx < W / sq; ++cx) {
                    ctx.fillStyle = (cx + b) % 2 ? "#1a1a1a" : "#f7f0e1"
                    ctx.fillRect(cx * sq, b * sq, sq, sq)
                }
            // vinyl record top right
            var rx = W - 150, ry = 250
            ctx.beginPath(); ctx.arc(rx, ry, 120, 0, 6.3); ctx.fillStyle = "#1a1a1a"; ctx.fill()
            ctx.strokeStyle = "#3a3a3a"; ctx.lineWidth = 2
            for (var gr = 60; gr < 118; gr += 9) { ctx.beginPath(); ctx.arc(rx, ry, gr, 0, 6.3); ctx.stroke() }
            ctx.beginPath(); ctx.arc(rx, ry, 42, 0, 6.3); ctx.fillStyle = "#c8102e"; ctx.fill()
            ctx.beginPath(); ctx.arc(rx, ry, 6, 0, 6.3); ctx.fillStyle = "#f7f0e1"; ctx.fill()
            // stars on the left
            star5(ctx, 130, 220, 46, "#c8102e"); star5(ctx, 230, 330, 28, "#1a1a1a"); star5(ctx, 90, 400, 22, "#c8102e")
        }
    }
}
