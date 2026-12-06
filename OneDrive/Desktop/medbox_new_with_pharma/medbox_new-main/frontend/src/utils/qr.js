import QRCode from "qrcode";
import jsQR from "jsqr";

/** Text prefix every MedBox medicine QR starts with (matches backend QR_PREFIX). */
export const QR_PREFIX = "MEDBOX:";

/**
 * Decode a QR code from an image/video/canvas source.
 * Downscales large sources first so continuous camera scanning stays cheap.
 * @param {CanvasImageSource} source
 * @param {number} width  natural width of source
 * @param {number} height natural height of source
 * @param {{maxSide?: number, tryInverted?: boolean}} opts
 * @returns {string|null} decoded text, or null if no QR code was found
 */
export function decodeQr(source, width, height, { maxSide = 1024, tryInverted = false } = {}) {
  if (!width || !height) return null;
  const scale = Math.min(1, maxSide / Math.max(width, height));
  const w = Math.max(1, Math.round(width * scale));
  const h = Math.max(1, Math.round(height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(source, 0, 0, w, h);
  const { data } = ctx.getImageData(0, 0, w, h);
  const hit = jsQR(data, w, h, { inversionAttempts: tryInverted ? "attemptBoth" : "dontInvert" });
  return hit?.data || null;
}

/** Load a data/object URL into an HTMLImageElement. */
export function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("Could not read that image."));
    img.src = src;
  });
}

/**
 * Render a printable QR label (white card: QR + medicine name + batch/expiry)
 * and return it as a PNG data URL. QR error correction is "M" so a printed,
 * slightly scuffed label still scans.
 */
export async function renderQrLabel(product, { qrSize = 640 } = {}) {
  const qrCanvas = document.createElement("canvas");
  await QRCode.toCanvas(qrCanvas, product.qrPayload, {
    width: qrSize,
    margin: 2,
    errorCorrectionLevel: "M",
    color: { dark: "#000000", light: "#ffffff" },
  });

  const pad = 40;
  const lines = [
    { text: [product.name, product.strength].filter(Boolean).join(" "), font: "700 40px sans-serif", color: "#111111" },
    { text: product.company ? `by ${product.company}` : "", font: "400 26px sans-serif", color: "#444444" },
    {
      text: [product.batchNumber && `Batch ${product.batchNumber}`, product.expiry && `EXP ${product.expiry}`]
        .filter(Boolean)
        .join("  ·  "),
      font: "400 26px sans-serif",
      color: "#444444",
    },
  ].filter((l) => l.text);

  const width = qrSize + pad * 2;
  const textHeight = lines.length * 44 + 10;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = qrSize + pad * 2 + textHeight;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(qrCanvas, pad, pad);
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  lines.forEach((l, i) => {
    ctx.font = l.font;
    ctx.fillStyle = l.color;
    ctx.fillText(l.text, width / 2, pad + qrSize + 10 + i * 44, width - pad);
  });
  return canvas.toDataURL("image/png");
}

/** Trigger a browser download of a data URL. */
export function downloadDataUrl(dataUrl, fileName) {
  const a = document.createElement("a");
  a.href = dataUrl;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export function qrFileName(product) {
  const safe = `${product.name}-${product.strength || ""}-${product.batchNumber || ""}`
    .replace(/[^A-Za-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return `medbox-qr-${safe || "medicine"}.png`;
}
