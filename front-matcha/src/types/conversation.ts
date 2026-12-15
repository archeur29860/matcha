export interface Match {
    id: string,
    low_user_id: string,
    high_user_id: string
}

export interface Conversation {
    match: Match,
    username: string,
    main_pic: string,
    online: boolean,
    unread_count: boolean
}

export interface Message {
    chat_id: string,
    from_user_id: string,
    message: string,
    sended_at: Date,
    is_read: boolean
}