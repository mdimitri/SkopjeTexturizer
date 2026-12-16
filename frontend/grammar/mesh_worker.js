import { bake } from "./mesh_batches.js";

self.onmessage = ({data}) => {
  const packets = bake(data);
  const transfer = packets.flatMap(b=>[b.positions.buffer,b.normals.buffer,b.colors.buffer,b.indices.buffer]);
  self.postMessage(packets,transfer);
};
