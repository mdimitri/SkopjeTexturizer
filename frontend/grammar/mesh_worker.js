import { bake } from "./mesh_batches.js?v=22";

self.onmessage = ({data}) => {
  const packets = bake(data);
  const transfer = packets.flatMap(b=>[b.positions.buffer,b.normals.buffer,b.colors.buffer,b.indices.buffer,...(b.rooms?[b.rooms.buffer]:[])]);
  self.postMessage(packets,transfer);
};
