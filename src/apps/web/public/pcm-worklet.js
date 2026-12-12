/* The Web Audio graph resamples device input to 16 kHz, using the browser's filter. */
class RehearsalPcm extends AudioWorkletProcessor {
  constructor() {
    super();
    this.seq = 0;
    this.index = 0;
    this.allocate();
    this.port.onmessage = ({ data }) => {
      if (data !== 'flush') return;
      if (this.index) {
        const tail = this.frame.slice(0, 8 + this.index * 2);
        this.port.postMessage(tail, [tail]);
        this.index = 0;
      }
      this.port.postMessage('flushed');
    };
  }

  allocate() {
    this.frame = new ArrayBuffer(8 + 1600 * 2);
    this.writer = new DataView(this.frame);
    this.writer.setUint32(0, this.seq, true);
    this.writer.setUint32(4, this.seq * 1600, true);
  }

  process(inputs) {
    const channels = inputs[0];
    if (channels?.length) {
      for (let position = 0; position < channels[0].length; position++) {
        let mixed = 0;
        for (const channel of channels) mixed += channel[position];
        const sample = Math.min(1, Math.max(-1, mixed / channels.length));
        this.writer.setInt16(8 + this.index * 2, Math.round(sample * (sample < 0 ? 32768 : 32767)), true);
        this.index++;
        if (this.index === 1600) {
          this.port.postMessage(this.frame, [this.frame]);
          this.seq++;
          this.index = 0;
          this.allocate();
        }
      }
    }
    return true;
  }
}

registerProcessor('rehearsal-pcm', RehearsalPcm);
