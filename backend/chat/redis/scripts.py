class RoomScripts:
    """Room changes run inside Redis as single steps.

    Every script starts by checking that the room still exists. A plain write could
    land just after the chat ended and leave a message behind that never expires.

    KEYS[1] is always the room hash; its message keys share the same prefix.
    """

    EXPIRE_ROOM = """
    local function expire_room(room, ttl)
        redis.call('EXPIRE', room, ttl)
        redis.call('EXPIRE', room .. ':messages', ttl)
        redis.call('EXPIRE', room .. ':order', ttl)
        redis.call('EXPIRE', room .. ':reactions', ttl)
        for _, member in ipairs(redis.call('HMGET', room, 'first', 'second')) do
            redis.call('EXPIRE', 'chat:active:' .. member, ttl)
        end
    end
    """

    # KEYS: room, invite, active(inviter), active(guest)
    # ARGV: room id, ttl, friendship, inviter, guest, inviter's and guest's join deadline
    OPEN = """
    local inviter_channel = redis.call('GET', KEYS[2])
    if not inviter_channel then return {'expired', ''} end
    redis.call('DEL', KEYS[2])
    if redis.call('EXISTS', KEYS[3], KEYS[4]) > 0 then return {'busy', ''} end
    redis.call('HSET', KEYS[1], 'friendship', ARGV[3], 'first', ARGV[4], 'second', ARGV[5],
        'away:' .. ARGV[4], ARGV[6], 'away:' .. ARGV[5], ARGV[7])
    redis.call('SET', KEYS[3], ARGV[1])
    redis.call('SET', KEYS[4], ARGV[1])
    for index = 1, 4 do
        if index ~= 2 then redis.call('EXPIRE', KEYS[index], ARGV[2]) end
    end
    return {'opened', inviter_channel}
    """

    # ARGV: user, partner, channel, now, ttl
    JOIN = (
        EXPIRE_ROOM
        + """
    if redis.call('EXISTS', KEYS[1]) == 0 then return {'gone', ''} end
    for index = 1, 2 do
        local deadline = redis.call('HGET', KEYS[1], 'away:' .. ARGV[index])
        if deadline and tonumber(deadline) < tonumber(ARGV[4]) then return {'overdue', ''} end
    end
    local previous = redis.call('HGET', KEYS[1], 'channel:' .. ARGV[1]) or ''
    redis.call('HSET', KEYS[1], 'channel:' .. ARGV[1], ARGV[3])
    redis.call('HDEL', KEYS[1], 'away:' .. ARGV[1])
    expire_room(KEYS[1], ARGV[5])
    return {'joined', previous}
    """
    )

    # ARGV: user, partner, channel, now, deadline
    LEAVE = (
        EXPIRE_ROOM
        + """
    if redis.call('HGET', KEYS[1], 'channel:' .. ARGV[1]) ~= ARGV[3] then return 0 end
    redis.call('HDEL', KEYS[1], 'channel:' .. ARGV[1])
    redis.call('HSET', KEYS[1], 'away:' .. ARGV[1], ARGV[5])
    local partner_deadline = redis.call('HGET', KEYS[1], 'away:' .. ARGV[2])
    if partner_deadline then
        local latest = math.max(tonumber(ARGV[5]), tonumber(partner_deadline))
        expire_room(KEYS[1], math.max(1, math.ceil(latest - tonumber(ARGV[4]))))
    end
    return 1
    """
    )

    # ARGV: message id, message json, history size, ttl
    APPEND = (
        EXPIRE_ROOM
        + """
    if redis.call('EXISTS', KEYS[1]) == 0 then return 'gone' end
    local messages, order = KEYS[1] .. ':messages', KEYS[1] .. ':order'
    if redis.call('HSETNX', messages, ARGV[1], ARGV[2]) == 0 then return 'duplicate' end
    redis.call('RPUSH', order, ARGV[1])
    if redis.call('LLEN', order) > tonumber(ARGV[3]) then
        local oldest = redis.call('LPOP', order)
        redis.call('HDEL', messages, oldest)
        for _, member in ipairs(redis.call('HMGET', KEYS[1], 'first', 'second')) do
            redis.call('HDEL', KEYS[1] .. ':reactions', oldest .. ':' .. member)
        end
    end
    expire_room(KEYS[1], ARGV[4])
    return 'stored'
    """
    )

    # ARGV: message id, user, reaction, ttl
    REACT = (
        EXPIRE_ROOM
        + """
    if redis.call('HEXISTS', KEYS[1] .. ':messages', ARGV[1]) == 0 then return 0 end
    local field = ARGV[1] .. ':' .. ARGV[2]
    if ARGV[3] == '' then
        redis.call('HDEL', KEYS[1] .. ':reactions', field)
    else
        redis.call('HSET', KEYS[1] .. ':reactions', field, ARGV[3])
    end
    expire_room(KEYS[1], ARGV[4])
    return 1
    """
    )

    # ARGV: message id, user
    SEEN = """
    if redis.call('EXISTS', KEYS[1]) == 0 then return 0 end
    if redis.call('HEXISTS', KEYS[1] .. ':messages', ARGV[1]) == 0 then return 0 end
    redis.call('HSET', KEYS[1], 'seen:' .. ARGV[2], ARGV[1])
    return 1
    """

    # ARGV: ttl
    TOUCH = (
        EXPIRE_ROOM
        + """
    if redis.call('EXISTS', KEYS[1]) == 1 then expire_room(KEYS[1], ARGV[1]) end
    """
    )

    # ARGV: room id
    END = """
    if redis.call('EXISTS', KEYS[1]) == 0 then return 0 end
    for _, member in ipairs(redis.call('HMGET', KEYS[1], 'first', 'second')) do
        local active = 'chat:active:' .. member
        if redis.call('GET', active) == ARGV[1] then redis.call('DEL', active) end
    end
    redis.call('DEL', KEYS[1], KEYS[1] .. ':messages', KEYS[1] .. ':order',
        KEYS[1] .. ':reactions')
    return 1
    """
