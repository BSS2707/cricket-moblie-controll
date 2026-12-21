(function (root) {
  "use strict";

  const protocol = Object.freeze({
    serviceUuid: "7a3c0001-9e76-4f2c-9b43-0d5f1c0c3a10",
    swingUuid: "7a3c0002-9e76-4f2c-9b43-0d5f1c0c3a10",
    hitUuid: "7a3c0003-9e76-4f2c-9b43-0d5f1c0c3a10",
    frameBytes: 8,
    opcodes: Object.freeze({ swing: 1, hit: 2, telemetry: 3 }),

    decodeFrame(input) {
      const bytes = input instanceof DataView
        ? new Uint8Array(input.buffer, input.byteOffset, input.byteLength)
        : input instanceof Uint8Array ? input : new Uint8Array(input);
      if (bytes.byteLength !== 8) throw new RangeError("Controller frame must be 8 bytes");
      const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const type = view.getUint8(0);
      const sequence = view.getUint8(1);
      if (type === 1) {
        return {
          type: "SWING",
          sequence,
          rotation: view.getUint16(2, true) / 10,
          direction: view.getInt16(4, true) / 100,
          power: view.getUint8(6),
          shotFlags: view.getUint8(7)
        };
      }
      if (type === 2) {
        return { type: "HIT", sequence, grade: view.getUint8(2) };
      }
      if (type === 3) {
        return {
          type: "TELEMETRY",
          sequence,
          acceleration: view.getUint16(2, true) / 100,
          rotation: view.getUint16(4, true) / 10,
          direction: view.getUint8(6) - 180
        };
      }
      throw new RangeError(`Unknown controller opcode ${type}`);
    },

    encodeHit(sequence, grade) {
      const packet = new Uint8Array(8);
      packet[0] = 2;
      packet[1] = Number(sequence) & 0xff;
      packet[2] = Math.max(0, Math.min(3, Number(grade) | 0));
      return packet;
    }
  });

  if (typeof module !== "undefined" && module.exports) module.exports = protocol;
  root.RCProtocol = protocol;
})(typeof globalThis !== "undefined" ? globalThis : this);