"""Franchise ids, names by season, colours and leagues.

Season = the year a season ends (1947 = 1946-47). Team codes in nba_elo.csv are FiveThirtyEight's; they are
grouped into franchises as in FiveThirtyEight's nbaallelo.csv (fran_id), except that the 1988-2002 Charlotte
Hornets go with today's Charlotte franchise, as the NBA counts them. Names are from each franchise's
Wikipedia article.
"""

# id: (colour, second colour, [538 codes], [(first season, last season, name), ...])
FRANCHISES = {
    'ATL': ('#c8102e', '#fdb927', ['TRI', 'MLH', 'STL', 'ATL'], [(1950, 1951, 'Tri-Cities Blackhawks'), (1952, 1955, 'Milwaukee Hawks'), (1956, 1968, 'St. Louis Hawks'), (1969, 9999, 'Atlanta Hawks')]),
    'BOS': ('#007a33', '#ba9653', ['BOS'], [(1947, 9999, 'Boston Celtics')]),
    'BKN': ('#000000', '#777d84', ['NJA', 'NYA', 'NYN', 'NJN', 'BRK'], [(1968, 1968, 'New Jersey Americans'), (1969, 1977, 'New York Nets'), (1978, 2012, 'New Jersey Nets'), (2013, 9999, 'Brooklyn Nets')]),
    'CHA': ('#1d1160', '#00788c', ['CHH', 'CHO'], [(1989, 2002, 'Charlotte Hornets'), (2005, 2014, 'Charlotte Bobcats'), (2015, 9999, 'Charlotte Hornets')]),
    'CHI': ('#ce1141', '#000000', ['CHI'], [(1967, 9999, 'Chicago Bulls')]),
    'CLE': ('#860038', '#fdbb30', ['CLE'], [(1971, 9999, 'Cleveland Cavaliers')]),
    'DAL': ('#00538c', '#b8c4ca', ['DAL'], [(1981, 9999, 'Dallas Mavericks')]),
    'DEN': ('#0e2240', '#fec524', ['DNR', 'DNA', 'DEN'], [(1968, 1974, 'Denver Rockets'), (1975, 9999, 'Denver Nuggets')]),
    'DET': ('#1d42ba', '#c8102e', ['FTW', 'DET'], [(1949, 1957, 'Fort Wayne Pistons'), (1958, 9999, 'Detroit Pistons')]),
    'GSW': ('#1d428a', '#ffc72c', ['PHW', 'SFW', 'GSW'], [(1947, 1962, 'Philadelphia Warriors'), (1963, 1971, 'San Francisco Warriors'), (1972, 9999, 'Golden State Warriors')]),
    'HOU': ('#ce1141', '#9ea2a2', ['SDR', 'HOU'], [(1968, 1971, 'San Diego Rockets'), (1972, 9999, 'Houston Rockets')]),
    'IND': ('#002d62', '#fdbb30', ['INA', 'IND'], [(1968, 9999, 'Indiana Pacers')]),
    'LAC': ('#c8102e', '#1d428a', ['BUF', 'SDC', 'LAC'], [(1971, 1978, 'Buffalo Braves'), (1979, 1984, 'San Diego Clippers'), (1985, 9999, 'Los Angeles Clippers')]),
    'LAL': ('#552583', '#fdb927', ['MNL', 'LAL'], [(1949, 1960, 'Minneapolis Lakers'), (1961, 9999, 'Los Angeles Lakers')]),
    'MEM': ('#5d76a9', '#12173f', ['VAN', 'MEM'], [(1996, 2001, 'Vancouver Grizzlies'), (2002, 9999, 'Memphis Grizzlies')]),
    'MIA': ('#98002e', '#f9a01b', ['MIA'], [(1989, 9999, 'Miami Heat')]),
    'MIL': ('#00471b', '#eee1c6', ['MIL'], [(1969, 9999, 'Milwaukee Bucks')]),
    'MIN': ('#0c2340', '#78be20', ['MIN'], [(1990, 9999, 'Minnesota Timberwolves')]),
    'NOP': ('#0c2340', '#c8102e', ['NOP', 'NOK'], [(2003, 2005, 'New Orleans Hornets'), (2006, 2007, 'New Orleans/Oklahoma City Hornets'), (2008, 2013, 'New Orleans Hornets'), (2014, 9999, 'New Orleans Pelicans')]),
    'NYK': ('#006bb6', '#f58426', ['NYK'], [(1947, 9999, 'New York Knicks')]),
    'OKC': ('#007ac1', '#ef3b24', ['SEA', 'OKC'], [(1968, 2008, 'Seattle SuperSonics'), (2009, 9999, 'Oklahoma City Thunder')]),
    'ORL': ('#0077c0', '#c4ced4', ['ORL'], [(1990, 9999, 'Orlando Magic')]),
    'PHI': ('#006bb6', '#ed174c', ['SYR', 'PHI'], [(1950, 1963, 'Syracuse Nationals'), (1964, 9999, 'Philadelphia 76ers')]),
    'PHX': ('#1d1160', '#e56020', ['PHO'], [(1969, 9999, 'Phoenix Suns')]),
    'POR': ('#e03a3e', '#000000', ['POR'], [(1971, 9999, 'Portland Trail Blazers')]),
    'SAC': ('#5a2d81', '#63727a', ['ROC', 'CIN', 'KCO', 'KCK', 'SAC'], [(1949, 1957, 'Rochester Royals'), (1958, 1972, 'Cincinnati Royals'), (1973, 1975, 'Kansas City–Omaha Kings'), (1976, 1985, 'Kansas City Kings'), (1986, 9999, 'Sacramento Kings')]),
    'SAS': ('#000000', '#c4ced4', ['DLC', 'TEX', 'SAA', 'SAS'], [(1968, 1970, 'Dallas Chaparrals'), (1971, 1971, 'Texas Chaparrals'), (1972, 1973, 'Dallas Chaparrals'), (1974, 9999, 'San Antonio Spurs')]),
    'TOR': ('#ce1141', '#000000', ['TOR'], [(1996, 9999, 'Toronto Raptors')]),
    'UTA': ('#002b5c', '#f9a01b', ['NOJ', 'UTA'], [(1975, 1979, 'New Orleans Jazz'), (1980, 9999, 'Utah Jazz')]),
    'WAS': ('#002b5c', '#e31837', ['CHP', 'CHZ', 'BAL', 'CAP', 'WSB', 'WAS'], [(1962, 1962, 'Chicago Packers'), (1963, 1963, 'Chicago Zephyrs'), (1964, 1973, 'Baltimore Bullets'), (1974, 1974, 'Capital Bullets'), (1975, 1997, 'Washington Bullets'), (1998, 9999, 'Washington Wizards')]),
}

# Defunct franchises: (colour, [538 codes], [(first, last, name), ...])
DEFUNCT = {
    'BLB': ('#e35205', ['BLB'], [(1948, 1955, 'Baltimore Bullets')]),
    'STB': ('#7a1f2b', ['STB'], [(1947, 1950, 'St. Louis Bombers')]),
    'WSC': ('#1f3a68', ['WSC'], [(1947, 1951, 'Washington Capitols')]),
    'CHS': ('#3b5998', ['CHS'], [(1947, 1950, 'Chicago Stags')]),
    'PRO': ('#4a6b8a', ['PRO'], [(1947, 1949, 'Providence Steamrollers')]),
    'DTF': ('#8a6d3b', ['DTF'], [(1947, 1947, 'Detroit Falcons')]),
    'TRH': ('#28457a', ['TRH'], [(1947, 1947, 'Toronto Huskies')]),
    'PIT': ('#333333', ['PIT'], [(1947, 1947, 'Pittsburgh Ironmen')]),
    'CLR': ('#a33', ['CLR'], [(1947, 1947, 'Cleveland Rebels')]),
    'INJ': ('#2a5c8a', ['INJ'], [(1949, 1949, 'Indianapolis Jets')]),
    'INO': ('#2a6c4a', ['INO'], [(1950, 1953, 'Indianapolis Olympians')]),
    'AND': ('#7a4a1f', ['AND'], [(1950, 1950, 'Anderson Packers')]),
    'SHE': ('#8b1a1a', ['SHE'], [(1950, 1950, 'Sheboygan Red Skins')]),
    'WAT': ('#2f4f4f', ['WAT'], [(1950, 1950, 'Waterloo Hawks')]),
    'DNN': ('#5a4a8a', ['DNN'], [(1950, 1950, 'Denver Nuggets')]),
    # ABA
    'KEN': ('#1f4e9c', ['KEN'], [(1968, 1976, 'Kentucky Colonels')]),
    'PIP': ('#3a5f8f', ['PTP', 'MNP', 'PTC'], [(1968, 1968, 'Pittsburgh Pipers'), (1969, 1969, 'Minnesota Pipers'), (1970, 1970, 'Pittsburgh Pipers'), (1971, 1972, 'Pittsburgh Condors')]),
    'FLO': ('#e87722', ['MNM', 'MMF', 'FLO'], [(1968, 1968, 'Minnesota Muskies'), (1969, 1970, 'Miami Floridians'), (1971, 1972, 'The Floridians')]),
    'MMS': ('#1f6f8b', ['NOB', 'MMP', 'MMT', 'MMS'], [(1968, 1970, 'New Orleans Buccaneers'), (1971, 1972, 'Memphis Pros'), (1973, 1974, 'Memphis Tams'), (1975, 1975, 'Memphis Sounds')]),
    'SSL': ('#2b5aa8', ['HSM', 'CAR', 'SSL'], [(1968, 1969, 'Houston Mavericks'), (1970, 1974, 'Carolina Cougars'), (1975, 1976, 'Spirits of St. Louis')]),
    'VIR': ('#b8860b', ['OAK', 'WSA', 'VIR'], [(1968, 1969, 'Oakland Oaks'), (1970, 1970, 'Washington Caps'), (1971, 1976, 'Virginia Squires')]),
    'UTS': ('#5b2a86', ['ANA', 'LAS', 'UTS'], [(1968, 1968, 'Anaheim Amigos'), (1969, 1970, 'Los Angeles Stars'), (1971, 1976, 'Utah Stars')]),
    'SDS': ('#1d6fa5', ['SDA', 'SDS'], [(1973, 1975, 'San Diego Conquistadors'), (1976, 1976, 'San Diego Sails')]),
}

CODE = {}
for fid, v in FRANCHISES.items():
    for c in v[2]:
        CODE[c] = fid
for fid, v in DEFUNCT.items():
    for c in v[1]:
        CODE[c] = fid

ABA_TEAMS = {'KEN', 'PIP', 'FLO', 'MMS', 'SSL', 'VIR', 'UTS', 'SDS', 'BKN', 'DEN', 'IND', 'SAS'}


def league(fid, season):
    if 1968 <= season <= 1976 and fid in ABA_TEAMS:
        return 'ABA'
    return 'BAA' if season <= 1949 else 'NBA'


def names(fid):
    return FRANCHISES[fid][3] if fid in FRANCHISES else DEFUNCT[fid][2]


def name(fid, season):
    ns = names(fid)
    for a, b, n in ns:
        if a <= season <= b:
            return n
    return ns[-1][2] if season > ns[-1][1] else ns[0][2]


def colours(fid):
    if fid in FRANCHISES:
        return FRANCHISES[fid][0], FRANCHISES[fid][1]
    return DEFUNCT[fid][0], '#999999'


# Wikipedia article team names (2022-23 on) -> franchise ids
WIKI_TEAMS = {v[3][-1][2]: k for k, v in FRANCHISES.items()}

# Short names used in Wikipedia game logs for opponents, when an opponent's row is missing
WIKI_SHORT = {
    'Atlanta': 'ATL', 'Boston': 'BOS', 'Brooklyn': 'BKN', 'Charlotte': 'CHA', 'Chicago': 'CHI', 'Cleveland': 'CLE',
    'Dallas': 'DAL', 'Denver': 'DEN', 'Detroit': 'DET', 'Golden State': 'GSW', 'Houston': 'HOU', 'Indiana': 'IND',
    'L.A. Clippers': 'LAC', 'LA Clippers': 'LAC', 'L.A. Lakers': 'LAL', 'LA Lakers': 'LAL', 'Memphis': 'MEM',
    'Miami': 'MIA', 'Milwaukee': 'MIL', 'Minnesota': 'MIN', 'New Orleans': 'NOP', 'New York': 'NYK',
    'Oklahoma City': 'OKC', 'Orlando': 'ORL', 'Philadelphia': 'PHI', 'Phoenix': 'PHX', 'Portland': 'POR',
    'Sacramento': 'SAC', 'San Antonio': 'SAS', 'Toronto': 'TOR', 'Utah': 'UTA', 'Washington': 'WAS',
}
