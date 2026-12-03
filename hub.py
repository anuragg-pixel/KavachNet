from collections import deque


class Server:
    def __init__(self, verifier):
        self.verifier = verifier
        self.received = []
        self.alerts = []

    def receive(self, packet):
        device_id, payload = self.verifier.open(packet)
        self.received.append((device_id, payload))
        if payload.get("fire"):
            self.alerts.append((device_id, payload))
        return device_id, payload


class Hub:
    def __init__(self, channel, server, sms_sink, buffer_size=200):
        self.channel = channel
        self.server = server
        self.sms_sink = sms_sink
        self.queue = deque(maxlen=buffer_size)
        self.link_up = True
        self.sms_sent = 0

    def set_link(self, up):
        self.link_up = up
        if up:
            self.flush()

    def flush(self):
        while self.queue:
            self.server.receive(self.queue.popleft())

    def send(self, payload):
        packet = self.channel.seal(payload)
        if self.link_up:
            self.flush()
            self.server.receive(packet)
            return "online"
        self.queue.append(packet)
        if payload.get("fire"):
            self.sms_sink(payload)
            self.sms_sent += 1
            return "buffered+sms"
        return "buffered"
