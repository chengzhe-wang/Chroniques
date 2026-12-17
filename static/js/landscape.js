// Gravure de paysage. Les mêmes graines donnent les mêmes décors hors ligne.
function paysage(world = 'home', id = 'main') {
  let seed = 1219
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const n = (min, max) => Math.round(min + rand() * (max - min))
  const list = (len, fn) => Array.from({ length: len }, (_, i) => fn(i)).join('')
  const grec = world === 'grece',
    nuit = world === 'enquete'
  const color = grec
    ? [
        '#182c49',
        '#47768b',
        '#edb06b',
        '#fde3a1',
        '#b48164',
        '#696b70',
        '#38586b',
        '#1b3d51',
        '#102837',
        '#081926',
      ]
    : nuit
      ? [
          '#081a28',
          '#1e384a',
          '#5a8185',
          '#d0d5b9',
          '#648589',
          '#446974',
          '#2a4e5e',
          '#183342',
          '#0a212e',
          '#061322',
        ]
      : [
          '#0b172b',
          '#243c59',
          '#c17769',
          '#ffd08b',
          '#945969',
          '#60465e',
          '#393c55',
          '#242e49',
          '#13243b',
          '#091627',
        ]
  const grad = (name, cs, radial = false) => {
    const tag = radial ? 'radialGradient' : 'linearGradient'
    return `<${tag} id="${id + name}" ${radial ? '' : 'x2="0%" y2="100%"'}>${cs.map(([at, c, o]) => `<stop offset="${at}%" stop-color="${c}" stop-opacity="${o ?? 1}"/>`).join('')}</${tag}>`
  }
  const url = (name) => 'url(#' + id + name + ')'
  const path = (d, c, more = '') => `<path d="${d}" fill="${c}" ${more}/>`
  const rect = (x, y, w, h, c, more = '') =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" ${more}/>`
  const dot = (x, y, r, c, opacity = 1) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" opacity="${opacity}"/>`
  const group = (x, y, s, inner, other = '') =>
    `<g transform="translate(${x} ${y}) scale(${s})" ${other}>${inner}</g>`
  const ridge = (anchors, rough, c, dt = 6) => {
    let line = ''
    for (let i = 1; i < anchors.length; i++) {
      let [x, y] = anchors[i - 1],
        [xx, yy] = anchors[i]
      for (let j = x; j < xx; j += dt)
        line += j + ',' + Math.round(y + ((yy - y) * (j - x)) / (xx - x) + n(-rough, rough)) + ' '
    }
    return path('M' + line + '1600,' + anchors.at(-1)[1] + ' V1010H0Z', c)
  }
  const tree = (x, y, h, c) =>
    `<use href="#${id}tree" transform="translate(${x} ${y}) scale(${(h / 100).toFixed(2)})" fill="${c}"/>`
  const pine = grec
    ? 'M-2 0L-2-12Q-15-17 0-104Q16-18 2-12L2 0Z'
    : 'M-2 0V-10L-17-7L-12-13L-23-9L-13-20L-18-18L-9-28L-20-24L-12-34L-15-32L-8-43L-16-38L-10-47L-13-45L-6-58L-12-55L-5-67L-9-65L-4-78L-6-76L0-105L4-81L3-81L9-66L4-68L11-57L6-59L14-46L9-48L17-38L8-41L20-24L11-27L21-16L13-17L23-8L13-12L15-7L2-10L2 0Z'
  const stars =
    list(238, () => dot(n(0, 1600), n(0, 495), rand() * 1.25 + 0.35, '#ffe9c3', rand() * 0.78 + 0.12)) +
    list(14, () =>
      group(
        n(10, 1590),
        n(60, 400),
        rand() + 0.35,
        path('M0-6L1-1L5 0L1 1L0 6L-1 1L-5 0L-1-1Z', '#fbe6b8'),
      ),
    )
  const windows = (x, y, nx, ny, w = 11, h = 16) =>
    list(nx, (i) =>
      list(ny, (j) =>
        rect(x + i * w, y + j * h, 3, 7, rand() < 0.52 ? '#ffcd79' : '#0a1a2e', 'rx="1.5"'),
      ),
    )
  const tower = (x, y, w, h, top, flag = false) => {
    let a =
      rect(x, y, w, h, color[8]) + rect(x, y, 5, h, color[6]) + rect(x - 3, y - 6, w + 6, 10, color[8])
    a += windows(x + 6, y + 9, Math.floor((w - 6) / 11), Math.floor(h / 21), 11, 21)
    a += path(
      `M${x - 6} ${y - 6} l7 -7 L${x + w / 2} ${y - top} L${x + w - 1} ${y - 13} l7 7Z`,
      color[8],
    )
    a += path(`M${x - 6} ${y - 6} l7 -7 L${x + w / 2} ${y - top} l-7 ${top - 8}Z`, color[5])
    if (flag)
      a +=
        rect(x + w / 2, y - top - 32, 2, 38, color[8]) +
        path(`M${x + w / 2} ${y - top - 32} q-18 10 -42 1 l13 8 -18 8 q30 -6 47 -1Z`, '#ad5447')
    return a
  }
  const castle =
    tower(1127, 428, 27, 105, 73) +
    tower(1088, 451, 28, 94, 53) +
    tower(1194, 435, 35, 111, 86, true) +
    rect(1100, 463, 170, 115, color[8]) +
    windows(1112, 473, 12, 4) +
    tower(1150, 390, 45, 165, 104, true) +
    tower(1245, 468, 40, 120, 67) +
    tower(1041, 494, 28, 72, 52) +
    tower(1106, 486, 35, 78, 67) +
    path('M1031 551 V521H1084L1104 508H1180L1193 491H1281V573Z', color[8]) +
    windows(1040, 531, 19, 2) +
    tower(1182, 501, 43, 58, 66) +
    tower(1291, 507, 26, 60, 54)
  const temple =
    path('M990 430L1165 346L1340 430Z', color[8]) +
    path('M1017 421L1165 354L1310 421Z', color[6]) +
    path('M1041 417L1165 360L1290 417Z', color[8]) +
    rect(1002, 434, 322, 17, color[8]) +
    list(9, (i) =>
      group(
        1013 + i * 37,
        451,
        1,
        rect(0, 0, 20, 104, color[8]) + rect(0, 1, 5, 100, color[6]) + rect(-5, 0, 30, 7, color[8]),
      ),
    ) +
    rect(993, 552, 345, 20, color[8]) +
    rect(979, 562, 373, 12, color[8])
  const manor =
    rect(1020, 422, 285, 150, color[8]) +
    path('M990 425L1048 342H1280L1336 425Z', color[8]) +
    rect(1086, 312, 17, 68, color[8]) +
    rect(1238, 304, 16, 51, color[8]) +
    windows(1039, 440, 14, 4, 19, 24) +
    tower(1025, 384, 52, 170, 77) +
    tower(1253, 398, 41, 160, 79) +
    path('M1100 560V412L1165 321L1230 412V574Z', color[8]) +
    windows(1138, 405, 4, 2, 15, 28) +
    rect(1143, 492, 41, 72, color[7], 'rx="20"') +
    dot(1165, 378, 13, '#edc586') +
    rect(1164, 364, 2, 29, color[8]) +
    rect(1151, 377, 29, 2, color[8])
  const sunX = world === 'home' ? 1065 : 1140
  const sky =
    rect(0, 0, 1600, 1010, url('sky')) +
    stars +
    dot(sunX, 395, 499, url('glow')) +
    dot(sunX, 395, 160, '#ffe4a8', 0.12) +
    dot(sunX, 395, 149, nuit ? '#fff5cd' : '#ffdf9c') +
    list(43, () =>
      group(
        n(0, 1650),
        n(312, 568),
        rand() * 1.35 + 0.4,
        path('M-150 0L-69-3L-55-8L-26-8L-15-12L20-13L46-5L80-5L157 0L58 2L38 4L-55 2Z', color[3]),
        'opacity=".20"',
      ),
    ) +
    list(10, () =>
      group(
        n(778, 1019),
        n(283, 441),
        rand() + 0.4,
        path('M-12 -5 Q-4 -5 0 0 Q6 -7 14 -6 Q5 -4 0 3Z', color[7]),
      ),
    )
  const peaks =
    ridge(
      [
        [0, 448],
        [190, 539],
        [505, 382],
        [833, 586],
        [929, 489],
        [1070, 590],
        [1358, 453],
        [1440, 390],
        [1600, 499],
      ],
      6,
      color[4],
    ) +
    ridge(
      [
        [0, 522],
        [224, 428],
        [507, 598],
        [691, 474],
        [900, 634],
        [1053, 538],
        [1220, 593],
        [1480, 430],
        [1600, 365],
      ],
      6,
      color[5],
    ) +
    ridge(
      [
        [0, 410],
        [205, 484],
        [320, 523],
        [466, 489],
        [647, 610],
        [690, 599],
        [807, 646],
        [864, 632],
        [930, 666],
        [1165, 602],
        [1457, 583],
        [1600, 516],
      ],
      4,
      color[6],
    )
  const lake =
    rect(0, 664, 1600, 350, url('water')) +
    list(340, () => {
      const y = n(666, 960),
        x = sunX + n(-425, 425)
      return rect(
        x,
        y,
        n(3, 110),
        rand() * 2 + 0.3,
        Math.abs(x - sunX) < 120 ? color[3] : color[5],
        `opacity="${(rand() * 0.51).toFixed(2)}"`,
      )
    })
  const land =
    (grec ? temple : nuit ? manor : castle) +
    list(80, () => {
      let x = n(950, 1600)
      return tree(x, 587 + Math.max(0, 1100 - x) * 0.44, n(20, 78), color[8])
    }) +
    path(
      'M835 674L910 643L989 596L1023 546L1114 554L1143 529L1207 539L1270 529L1340 548L1432 517L1600 515V682L980 677Z',
      color[8],
    ) +
    path(
      'M835 674L910 643L989 596L1023 546L1114 554L1049 566L1030 607L993 637L1066 614L1013 655Z',
      color[7],
    ) +
    path('M1173 539L1113 585L1115 601L1152 597L1091 662L1148 624L1182 600L1146 590Z', color[7]) +
    list(200, () => {
      let x = n(1170, 1610)
      return tree(x, 701 - (x - 1170) * 0.26, n(24, 128), color[9])
    }) +
    path('M1094 708L1286 641L1600 522V720Z', color[9]) +
    list(225, () => {
      let x = n(0, 834)
      return tree(x, 458 + x * 0.338, n(43, 128), color[8])
    }) +
    path('M0 390L865 744L0 752Z', color[8]) +
    list(170, () => {
      let x = n(0, 790)
      return tree(x, 588 + x * 0.27, n(28, 173), color[9])
    }) +
    path('M0 533L839 814L0 807Z', color[9]) +
    list(110, () => {
      let x = n(1280, 1610)
      return tree(x, 835 - (x - 1280) * 0.48, n(40, 235), color[9])
    }) +
    ridge(
      [
        [0, 556],
        [415, 715],
        [670, 777],
        [877, 881],
        [1030, 900],
        [1190, 839],
        [1413, 761],
        [1600, 653],
      ],
      8,
      color[9],
    ) +
    tree(80, 796, 532, '#081421') +
    tree(190, 815, 340, '#081421') +
    tree(1520, 845, 604, '#081421') +
    tree(1420, 860, 351, '#081421') +
    tree(1362, 894, 260, '#081421') +
    list(90, () => tree(n(0, 710), 923, n(48, 180), '#081421'))
  return `<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
    <defs>
      ${grad('sky', [
        [0, color[0]],
        [27, color[1]],
        [49, color[2]],
        [65, color[3]],
      ])}
      ${grad(
        'glow',
        [
          [0, color[3], 0.94],
          [40, color[3], 0.52],
          [100, color[3], 0],
        ],
        true,
      )}
      ${grad('water', [
        [0, color[2]],
        [34, color[5]],
        [85, color[8]],
      ])}
      ${grad('fade', [
        [0, '#081421', 0],
        [65, '#081421', 0.05],
        [100, '#081421', 0.86],
      ])}
      <path id="${id}tree" d="${pine}"/>
    </defs>
    ${sky + peaks + lake + land + rect(0, 0, 1600, 1010, url('fade'))}
  </svg>`
}
