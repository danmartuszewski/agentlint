#ifndef PACKETS_H
#define PACKETS_H

#define PACKET_MAX_BYTES 48
#define PACKET_HEADER_BYTES 6

enum packet_type {
    PACKET_STATUS = 1,
    PACKET_OUTDOOR = 2,
    /* 3 was the old pairing packet, removed in 3.2 */
    PACKET_ALARM = 4,
    PACKET_SETTINGS = 5
};

#endif
