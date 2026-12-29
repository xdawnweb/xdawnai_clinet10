# Julia context engine: cleans and trims the chat history
using HTTP, JSON3

const MAX_CHARS = 400_000
const MAX_TURNS = 40

function prepare(messages)
    kept = Dict{String,String}[]
    total = 0
    for m in Iterators.reverse(messages)
        text = String(strip(String(m.content)))
        isempty(text) && continue
        total += length(text)
        # the newest message is always kept, whatever its length
        (!isempty(kept) && (total > MAX_CHARS || length(kept) >= MAX_TURNS)) && break
        pushfirst!(kept, Dict("role" => String(m.role), "content" => text))
    end
    # the conversation must start with a user message
    while !isempty(kept) && kept[1]["role"] != "user"
        popfirst!(kept)
    end
    return kept
end

function handler(req::HTTP.Request)
    try
        data = JSON3.read(req.body)
        return HTTP.Response(200, JSON3.write(Dict("messages" => prepare(data.messages))))
    catch err
        @error "engine error" exception = err
        return HTTP.Response(400, "bad request")
    end
end

HTTP.serve(handler, "127.0.0.1", 8001)
