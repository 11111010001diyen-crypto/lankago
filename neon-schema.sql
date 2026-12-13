-- LankaGo tables for Neon (PostgreSQL). Login is handled by Firebase Authentication.
-- Run once in the Neon SQL Editor.

create table if not exists public.profiles (
    user_id text primary key,                 -- Firebase user ID
    email text not null unique,
    full_name text not null check (char_length(trim(full_name)) between 2 and 120),
    phone text not null unique check (phone ~ '^[0-9]{10}$'),
    accepted_terms_at timestamptz,
    terms_version text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.bookings (
    id bigint generated always as identity primary key,
    user_id text not null references public.profiles(user_id) on delete cascade,
    booking_reference text not null unique check (booking_reference ~ '^LG-[A-Z0-9]{10}$'),
    from_location text not null check (char_length(trim(from_location)) between 1 and 180),
    to_location text not null check (char_length(trim(to_location)) between 1 and 180),
    from_name text,
    from_area text,
    to_name text,
    to_area text,
    travel_date date not null,
    mode text not null check (mode in ('train', 'bus', 'car', 'three-wheel')),
    bus_type text,
    train_class text,
    passengers integer not null check (passengers between 1 and 100),
    units integer not null check (units >= 1),
    unit_price numeric(12, 2) not null check (unit_price >= 0),
    total_price numeric(12, 2) not null check (total_price >= 0),
    lead_passenger_name text not null check (char_length(trim(lead_passenger_name)) between 2 and 120),
    passenger_names text[] not null default '{}',
    seat_numbers text[] not null default '{}',
    contact_number text not null check (contact_number ~ '^[0-9]{10}$'),
    assistance_notes text,
    payment_method text not null check (payment_method in ('card', 'cash')),
    payment_status text not null check (payment_status in ('paid_demo', 'pending_cash')),
    created_at timestamptz not null default now(),
    constraint bookings_transport_class_matches_mode check (
        (mode = 'bus' and bus_type is not null and train_class is null)
        or (mode = 'train' and train_class is not null and bus_type is null)
        or (mode in ('car', 'three-wheel') and bus_type is null and train_class is null)),
    constraint bookings_passenger_names_count_check check (
        (mode in ('train', 'bus') and cardinality(passenger_names) = passengers)
        or (mode in ('car', 'three-wheel') and cardinality(passenger_names) = 1)),
    constraint bookings_seat_numbers_count_check check (
        (mode in ('train', 'bus') and cardinality(seat_numbers) = passengers)
        or (mode in ('car', 'three-wheel') and cardinality(seat_numbers) = 0))
);

create index if not exists bookings_user_id_created_at_idx on public.bookings (user_id, created_at desc);
create index if not exists bookings_user_id_reference_idx on public.bookings (user_id, booking_reference);
