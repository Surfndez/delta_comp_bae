import { wsconnect } from "@nats-io/nats-core";


async function getCONN() {
	globalThis.CONN = globalThis.CONN || null;
	if (globalThis.CONN !== null) {
		console.log("Using existing NATS server connection")
		return globalThis.CONN;
	}
	globalThis.CONN = await wsconnect({
		servers: ["ws://"+location.hostname+":8080/"],
	})
	console.log("Connected to NATS server")
	return globalThis.CONN;
}

export default getCONN;
