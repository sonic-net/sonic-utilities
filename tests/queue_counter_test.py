import json
import os
import sys

from click.testing import CliRunner
from unittest import TestCase
from swsscommon.swsscommon import ConfigDBConnector

from .mock_tables import dbconnector

import show.main as show
import clear.main as clear
from utilities_common.cli import json_dump
from utilities_common.db import Db

test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")
sys.path.insert(0, test_path)
sys.path.insert(0, modules_path)


show_queue_counters = """\
For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet0    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC1              60               43           39             1       N/A        N/A       N/A
Ethernet0    UC2              82                7           39            21       N/A        N/A       N/A
Ethernet0    UC3              52               70           19            76       N/A        N/A       N/A
Ethernet0    UC4              11               59           12            94       N/A        N/A       N/A
Ethernet0    UC5              36               62           35            40       N/A        N/A       N/A
Ethernet0    UC6              49               91            2            88       N/A        N/A       N/A
Ethernet0    UC7              33               17           94            74       N/A        N/A       N/A
Ethernet0    UC8              40               71           95            33       N/A        N/A       N/A
Ethernet0    UC9              54                8           93            78       N/A        N/A       N/A
Ethernet0   MC10              83               96           74             9       N/A        N/A       N/A
Ethernet0   MC11              15               60           61            31       N/A        N/A       N/A
Ethernet0   MC12              45               52           82            94       N/A        N/A       N/A
Ethernet0   MC13              55               88           89            52       N/A        N/A       N/A
Ethernet0   MC14              14               70           95            79       N/A        N/A       N/A
Ethernet0   MC15              68               60           66            81       N/A        N/A       N/A
Ethernet0   MC16              63                4           48            76       N/A        N/A       N/A
Ethernet0   MC17              41               73           77            74       N/A        N/A       N/A
Ethernet0   MC18              60               21           56            54       N/A        N/A       N/A
Ethernet0   MC19              57               31           12            39       N/A        N/A       N/A
Ethernet0  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet4    UC0              41               96           70            98       N/A        N/A       N/A
Ethernet4    UC1              18               49           63            36       N/A        N/A       N/A
Ethernet4    UC2              99               90            3            15       N/A        N/A       N/A
Ethernet4    UC3              60               89           48            41       N/A        N/A       N/A
Ethernet4    UC4               8               84           82            94       N/A        N/A       N/A
Ethernet4    UC5              83               15           75            92       N/A        N/A       N/A
Ethernet4    UC6              84               26           50            71       N/A        N/A       N/A
Ethernet4    UC7              27               19           49            80       N/A        N/A       N/A
Ethernet4    UC8              13               89           13            33       N/A        N/A       N/A
Ethernet4    UC9              43               48           86            31       N/A        N/A       N/A
Ethernet4   MC10              50                1           57            82       N/A        N/A       N/A
Ethernet4   MC11              67               99           84            59       N/A        N/A       N/A
Ethernet4   MC12               4               58           27             5       N/A        N/A       N/A
Ethernet4   MC13              74                5           57            39       N/A        N/A       N/A
Ethernet4   MC14              21               59            4            14       N/A        N/A       N/A
Ethernet4   MC15              24               61           19            53       N/A        N/A       N/A
Ethernet4   MC16              51               15           15            32       N/A        N/A       N/A
Ethernet4   MC17              98               18           23            15       N/A        N/A       N/A
Ethernet4   MC18              41               34            9            57       N/A        N/A       N/A
Ethernet4   MC19              57                7           18            99       N/A        N/A       N/A
Ethernet4  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet8    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC1              38               17           68            91       N/A        N/A       N/A
Ethernet8    UC2              16               65           79            51       N/A        N/A       N/A
Ethernet8    UC3              11               97           63            72       N/A        N/A       N/A
Ethernet8    UC4              54               89           62            62       N/A        N/A       N/A
Ethernet8    UC5              13               84           30            59       N/A        N/A       N/A
Ethernet8    UC6              49               67           99            85       N/A        N/A       N/A
Ethernet8    UC7               2               63           38            88       N/A        N/A       N/A
Ethernet8    UC8               0               82           93            43       N/A        N/A       N/A
Ethernet8    UC9              80               17           91            61       N/A        N/A       N/A
Ethernet8   MC10              81               63           76            73       N/A        N/A       N/A
Ethernet8   MC11              29               16           29            66       N/A        N/A       N/A
Ethernet8   MC12              32               12           61            35       N/A        N/A       N/A
Ethernet8   MC13              79               17           72            93       N/A        N/A       N/A
Ethernet8   MC14              23               21           67            50       N/A        N/A       N/A
Ethernet8   MC15              37               10           97            14       N/A        N/A       N/A
Ethernet8   MC16              30               17           74            43       N/A        N/A       N/A
Ethernet8   MC17               0               63           54            84       N/A        N/A       N/A
Ethernet8   MC18              69               88           24            79       N/A        N/A       N/A
Ethernet8   MC19              20               12           84             3       N/A        N/A       N/A
Ethernet8  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

"""
show_queue_counters_nz = """\
For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet0    UC1              60               43           39             1       N/A        N/A       N/A
Ethernet0    UC2              82                7           39            21       N/A        N/A       N/A
Ethernet0    UC3              52               70           19            76       N/A        N/A       N/A
Ethernet0    UC4              11               59           12            94       N/A        N/A       N/A
Ethernet0    UC5              36               62           35            40       N/A        N/A       N/A
Ethernet0    UC6              49               91            2            88       N/A        N/A       N/A
Ethernet0    UC7              33               17           94            74       N/A        N/A       N/A
Ethernet0    UC8              40               71           95            33       N/A        N/A       N/A
Ethernet0    UC9              54                8           93            78       N/A        N/A       N/A
Ethernet0   MC10              83               96           74             9       N/A        N/A       N/A
Ethernet0   MC11              15               60           61            31       N/A        N/A       N/A
Ethernet0   MC12              45               52           82            94       N/A        N/A       N/A
Ethernet0   MC13              55               88           89            52       N/A        N/A       N/A
Ethernet0   MC14              14               70           95            79       N/A        N/A       N/A
Ethernet0   MC15              68               60           66            81       N/A        N/A       N/A
Ethernet0   MC16              63                4           48            76       N/A        N/A       N/A
Ethernet0   MC17              41               73           77            74       N/A        N/A       N/A
Ethernet0   MC18              60               21           56            54       N/A        N/A       N/A
Ethernet0   MC19              57               31           12            39       N/A        N/A       N/A
Ethernet0  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet4    UC0              41               96           70            98       N/A        N/A       N/A
Ethernet4    UC1              18               49           63            36       N/A        N/A       N/A
Ethernet4    UC2              99               90            3            15       N/A        N/A       N/A
Ethernet4    UC3              60               89           48            41       N/A        N/A       N/A
Ethernet4    UC4               8               84           82            94       N/A        N/A       N/A
Ethernet4    UC5              83               15           75            92       N/A        N/A       N/A
Ethernet4    UC6              84               26           50            71       N/A        N/A       N/A
Ethernet4    UC7              27               19           49            80       N/A        N/A       N/A
Ethernet4    UC8              13               89           13            33       N/A        N/A       N/A
Ethernet4    UC9              43               48           86            31       N/A        N/A       N/A
Ethernet4   MC10              50                1           57            82       N/A        N/A       N/A
Ethernet4   MC11              67               99           84            59       N/A        N/A       N/A
Ethernet4   MC12               4               58           27             5       N/A        N/A       N/A
Ethernet4   MC13              74                5           57            39       N/A        N/A       N/A
Ethernet4   MC14              21               59            4            14       N/A        N/A       N/A
Ethernet4   MC15              24               61           19            53       N/A        N/A       N/A
Ethernet4   MC16              51               15           15            32       N/A        N/A       N/A
Ethernet4   MC17              98               18           23            15       N/A        N/A       N/A
Ethernet4   MC18              41               34            9            57       N/A        N/A       N/A
Ethernet4   MC19              57                7           18            99       N/A        N/A       N/A
Ethernet4  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet8    UC1              38               17           68            91       N/A        N/A       N/A
Ethernet8    UC2              16               65           79            51       N/A        N/A       N/A
Ethernet8    UC3              11               97           63            72       N/A        N/A       N/A
Ethernet8    UC4              54               89           62            62       N/A        N/A       N/A
Ethernet8    UC5              13               84           30            59       N/A        N/A       N/A
Ethernet8    UC6              49               67           99            85       N/A        N/A       N/A
Ethernet8    UC7               2               63           38            88       N/A        N/A       N/A
Ethernet8    UC8               0               82           93            43       N/A        N/A       N/A
Ethernet8    UC9              80               17           91            61       N/A        N/A       N/A
Ethernet8   MC10              81               63           76            73       N/A        N/A       N/A
Ethernet8   MC11              29               16           29            66       N/A        N/A       N/A
Ethernet8   MC12              32               12           61            35       N/A        N/A       N/A
Ethernet8   MC13              79               17           72            93       N/A        N/A       N/A
Ethernet8   MC14              23               21           67            50       N/A        N/A       N/A
Ethernet8   MC15              37               10           97            14       N/A        N/A       N/A
Ethernet8   MC16              30               17           74            43       N/A        N/A       N/A
Ethernet8   MC17               0               63           54            84       N/A        N/A       N/A
Ethernet8   MC18              69               88           24            79       N/A        N/A       N/A
Ethernet8   MC19              20               12           84             3       N/A        N/A       N/A
Ethernet8  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

"""

show_queue_counters_with_clear = ["""\
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet0    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC1               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC2               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC3               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC4               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC5               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC6               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC7               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC8               0                0            0             0       N/A        N/A       N/A
Ethernet0    UC9               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC10               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC11               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC12               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC13               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC14               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC15               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC16               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC17               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC18               0                0            0             0       N/A        N/A       N/A
Ethernet0   MC19               0                0            0             0       N/A        N/A       N/A
Ethernet0  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet0  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A
""", """\
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet4    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC1               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC2               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC3               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC4               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC5               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC6               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC7               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC8               0                0            0             0       N/A        N/A       N/A
Ethernet4    UC9               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC10               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC11               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC12               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC13               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC14               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC15               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC16               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC17               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC18               0                0            0             0       N/A        N/A       N/A
Ethernet4   MC19               0                0            0             0       N/A        N/A       N/A
Ethernet4  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet4  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A
""", """\
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet8    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC1               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC2               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC3               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC4               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC5               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC6               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC7               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC8               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC9               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC10               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC11               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC12               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC13               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC14               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC15               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC16               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC17               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC18               0                0            0             0       N/A        N/A       N/A
Ethernet8   MC19               0                0            0             0       N/A        N/A       N/A
Ethernet8  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A
"""]

show_queue_counters_port = """\
For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet8    UC0               0                0            0             0       N/A        N/A       N/A
Ethernet8    UC1              38               17           68            91       N/A        N/A       N/A
Ethernet8    UC2              16               65           79            51       N/A        N/A       N/A
Ethernet8    UC3              11               97           63            72       N/A        N/A       N/A
Ethernet8    UC4              54               89           62            62       N/A        N/A       N/A
Ethernet8    UC5              13               84           30            59       N/A        N/A       N/A
Ethernet8    UC6              49               67           99            85       N/A        N/A       N/A
Ethernet8    UC7               2               63           38            88       N/A        N/A       N/A
Ethernet8    UC8               0               82           93            43       N/A        N/A       N/A
Ethernet8    UC9              80               17           91            61       N/A        N/A       N/A
Ethernet8   MC10              81               63           76            73       N/A        N/A       N/A
Ethernet8   MC11              29               16           29            66       N/A        N/A       N/A
Ethernet8   MC12              32               12           61            35       N/A        N/A       N/A
Ethernet8   MC13              79               17           72            93       N/A        N/A       N/A
Ethernet8   MC14              23               21           67            50       N/A        N/A       N/A
Ethernet8   MC15              37               10           97            14       N/A        N/A       N/A
Ethernet8   MC16              30               17           74            43       N/A        N/A       N/A
Ethernet8   MC17               0               63           54            84       N/A        N/A       N/A
Ethernet8   MC18              69               88           24            79       N/A        N/A       N/A
Ethernet8   MC19              20               12           84             3       N/A        N/A       N/A
Ethernet8  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

"""
show_queue_counters_port_nz = """\
For namespace :
     Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Pkts/s    Bytes/s    Bits/s
---------  -----  --------------  ---------------  -----------  ------------  --------  ---------  --------
Ethernet8    UC1              38               17           68            91       N/A        N/A       N/A
Ethernet8    UC2              16               65           79            51       N/A        N/A       N/A
Ethernet8    UC3              11               97           63            72       N/A        N/A       N/A
Ethernet8    UC4              54               89           62            62       N/A        N/A       N/A
Ethernet8    UC5              13               84           30            59       N/A        N/A       N/A
Ethernet8    UC6              49               67           99            85       N/A        N/A       N/A
Ethernet8    UC7               2               63           38            88       N/A        N/A       N/A
Ethernet8    UC8               0               82           93            43       N/A        N/A       N/A
Ethernet8    UC9              80               17           91            61       N/A        N/A       N/A
Ethernet8   MC10              81               63           76            73       N/A        N/A       N/A
Ethernet8   MC11              29               16           29            66       N/A        N/A       N/A
Ethernet8   MC12              32               12           61            35       N/A        N/A       N/A
Ethernet8   MC13              79               17           72            93       N/A        N/A       N/A
Ethernet8   MC14              23               21           67            50       N/A        N/A       N/A
Ethernet8   MC15              37               10           97            14       N/A        N/A       N/A
Ethernet8   MC16              30               17           74            43       N/A        N/A       N/A
Ethernet8   MC17               0               63           54            84       N/A        N/A       N/A
Ethernet8   MC18              69               88           24            79       N/A        N/A       N/A
Ethernet8   MC19              20               12           84             3       N/A        N/A       N/A
Ethernet8  ALL20             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL21             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL22             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL23             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL24             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL25             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL26             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL27             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL28             N/A              N/A          N/A           N/A       N/A        N/A       N/A
Ethernet8  ALL29             N/A              N/A          N/A           N/A       N/A        N/A       N/A

"""

show_queue_counters_json = """\
{
  "Ethernet0": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "9",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "83"
    },
    "MC11": {
      "dropbytes": "31",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "15"
    },
    "MC12": {
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "52",
      "totalpacket": "45"
    },
    "MC13": {
      "dropbytes": "52",
      "droppacket": "89",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "55"
    },
    "MC14": {
      "dropbytes": "79",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "70",
      "totalpacket": "14"
    },
    "MC15": {
      "dropbytes": "81",
      "droppacket": "66",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "68"
    },
    "MC16": {
      "dropbytes": "76",
      "droppacket": "48",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "4",
      "totalpacket": "63"
    },
    "MC17": {
      "dropbytes": "74",
      "droppacket": "77",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "73",
      "totalpacket": "41"
    },
    "MC18": {
      "dropbytes": "54",
      "droppacket": "56",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "60"
    },
    "MC19": {
      "dropbytes": "39",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "31",
      "totalpacket": "57"
    },
    "UC0": {
      "dropbytes": "0",
      "droppacket": "0",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "0",
      "totalpacket": "0"
    },
    "UC1": {
      "dropbytes": "1",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "43",
      "totalpacket": "60"
    },
    "UC2": {
      "dropbytes": "21",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "82"
    },
    "UC3": {
      "dropbytes": "76",
      "droppacket": "19",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "70",
      "totalpacket": "52"
    },
    "UC4": {
      "dropbytes": "94",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "11"
    },
    "UC5": {
      "dropbytes": "40",
      "droppacket": "35",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "62",
      "totalpacket": "36"
    },
    "UC6": {
      "dropbytes": "88",
      "droppacket": "2",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "91",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "74",
      "droppacket": "94",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "33"
    },
    "UC8": {
      "dropbytes": "33",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "71",
      "totalpacket": "40"
    },
    "UC9": {
      "dropbytes": "78",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "8",
      "totalpacket": "54"
    }
  },
  "Ethernet4": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "82",
      "droppacket": "57",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "1",
      "totalpacket": "50"
    },
    "MC11": {
      "dropbytes": "59",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "99",
      "totalpacket": "67"
    },
    "MC12": {
      "dropbytes": "5",
      "droppacket": "27",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "58",
      "totalpacket": "4"
    },
    "MC13": {
      "dropbytes": "39",
      "droppacket": "57",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "5",
      "totalpacket": "74"
    },
    "MC14": {
      "dropbytes": "14",
      "droppacket": "4",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "21"
    },
    "MC15": {
      "dropbytes": "53",
      "droppacket": "19",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "61",
      "totalpacket": "24"
    },
    "MC16": {
      "dropbytes": "32",
      "droppacket": "15",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "15",
      "totalpacket": "51"
    },
    "MC17": {
      "dropbytes": "15",
      "droppacket": "23",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "18",
      "totalpacket": "98"
    },
    "MC18": {
      "dropbytes": "57",
      "droppacket": "9",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "34",
      "totalpacket": "41"
    },
    "MC19": {
      "dropbytes": "99",
      "droppacket": "18",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "57"
    },
    "UC0": {
      "dropbytes": "98",
      "droppacket": "70",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "41"
    },
    "UC1": {
      "dropbytes": "36",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "49",
      "totalpacket": "18"
    },
    "UC2": {
      "dropbytes": "15",
      "droppacket": "3",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "90",
      "totalpacket": "99"
    },
    "UC3": {
      "dropbytes": "41",
      "droppacket": "48",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "60"
    },
    "UC4": {
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "8"
    },
    "UC5": {
      "dropbytes": "92",
      "droppacket": "75",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "15",
      "totalpacket": "83"
    },
    "UC6": {
      "dropbytes": "71",
      "droppacket": "50",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "26",
      "totalpacket": "84"
    },
    "UC7": {
      "dropbytes": "80",
      "droppacket": "49",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "19",
      "totalpacket": "27"
    },
    "UC8": {
      "dropbytes": "33",
      "droppacket": "13",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "13"
    },
    "UC9": {
      "dropbytes": "31",
      "droppacket": "86",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "48",
      "totalpacket": "43"
    }
  },
  "Ethernet8": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "73",
      "droppacket": "76",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "81"
    },
    "MC11": {
      "dropbytes": "66",
      "droppacket": "29",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "16",
      "totalpacket": "29"
    },
    "MC12": {
      "dropbytes": "35",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "32"
    },
    "MC13": {
      "dropbytes": "93",
      "droppacket": "72",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "79"
    },
    "MC14": {
      "dropbytes": "50",
      "droppacket": "67",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "23"
    },
    "MC15": {
      "dropbytes": "14",
      "droppacket": "97",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "10",
      "totalpacket": "37"
    },
    "MC16": {
      "dropbytes": "43",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "30"
    },
    "MC17": {
      "dropbytes": "84",
      "droppacket": "54",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "0"
    },
    "MC18": {
      "dropbytes": "79",
      "droppacket": "24",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "69"
    },
    "MC19": {
      "dropbytes": "3",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "20"
    },
    "UC0": {
      "dropbytes": "0",
      "droppacket": "0",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "0",
      "totalpacket": "0"
    },
    "UC1": {
      "dropbytes": "91",
      "droppacket": "68",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "38"
    },
    "UC2": {
      "dropbytes": "51",
      "droppacket": "79",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "65",
      "totalpacket": "16"
    },
    "UC3": {
      "dropbytes": "72",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "97",
      "totalpacket": "11"
    },
    "UC4": {
      "dropbytes": "62",
      "droppacket": "62",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "54"
    },
    "UC5": {
      "dropbytes": "59",
      "droppacket": "30",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "13"
    },
    "UC6": {
      "dropbytes": "85",
      "droppacket": "99",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "67",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "88",
      "droppacket": "38",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "2"
    },
    "UC8": {
      "dropbytes": "43",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "82",
      "totalpacket": "0"
    },
    "UC9": {
      "dropbytes": "61",
      "droppacket": "91",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "80"
    }
  }
}"""

show_queue_counters_json_nz = """\
{
  "Ethernet0": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "9",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "83"
    },
    "MC11": {
      "dropbytes": "31",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "15"
    },
    "MC12": {
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "52",
      "totalpacket": "45"
    },
    "MC13": {
      "dropbytes": "52",
      "droppacket": "89",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "55"
    },
    "MC14": {
      "dropbytes": "79",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "70",
      "totalpacket": "14"
    },
    "MC15": {
      "dropbytes": "81",
      "droppacket": "66",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "68"
    },
    "MC16": {
      "dropbytes": "76",
      "droppacket": "48",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "4",
      "totalpacket": "63"
    },
    "MC17": {
      "dropbytes": "74",
      "droppacket": "77",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "73",
      "totalpacket": "41"
    },
    "MC18": {
      "dropbytes": "54",
      "droppacket": "56",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "60"
    },
    "MC19": {
      "dropbytes": "39",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "31",
      "totalpacket": "57"
    },
    "UC1": {
      "dropbytes": "1",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "43",
      "totalpacket": "60"
    },
    "UC2": {
      "dropbytes": "21",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "82"
    },
    "UC3": {
      "dropbytes": "76",
      "droppacket": "19",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "70",
      "totalpacket": "52"
    },
    "UC4": {
      "dropbytes": "94",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "11"
    },
    "UC5": {
      "dropbytes": "40",
      "droppacket": "35",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "62",
      "totalpacket": "36"
    },
    "UC6": {
      "dropbytes": "88",
      "droppacket": "2",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "91",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "74",
      "droppacket": "94",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "33"
    },
    "UC8": {
      "dropbytes": "33",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "71",
      "totalpacket": "40"
    },
    "UC9": {
      "dropbytes": "78",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "8",
      "totalpacket": "54"
    }
  },
  "Ethernet4": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "82",
      "droppacket": "57",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "1",
      "totalpacket": "50"
    },
    "MC11": {
      "dropbytes": "59",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "99",
      "totalpacket": "67"
    },
    "MC12": {
      "dropbytes": "5",
      "droppacket": "27",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "58",
      "totalpacket": "4"
    },
    "MC13": {
      "dropbytes": "39",
      "droppacket": "57",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "5",
      "totalpacket": "74"
    },
    "MC14": {
      "dropbytes": "14",
      "droppacket": "4",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "21"
    },
    "MC15": {
      "dropbytes": "53",
      "droppacket": "19",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "61",
      "totalpacket": "24"
    },
    "MC16": {
      "dropbytes": "32",
      "droppacket": "15",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "15",
      "totalpacket": "51"
    },
    "MC17": {
      "dropbytes": "15",
      "droppacket": "23",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "18",
      "totalpacket": "98"
    },
    "MC18": {
      "dropbytes": "57",
      "droppacket": "9",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "34",
      "totalpacket": "41"
    },
    "MC19": {
      "dropbytes": "99",
      "droppacket": "18",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "57"
    },
    "UC0": {
      "dropbytes": "98",
      "droppacket": "70",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "41"
    },
    "UC1": {
      "dropbytes": "36",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "49",
      "totalpacket": "18"
    },
    "UC2": {
      "dropbytes": "15",
      "droppacket": "3",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "90",
      "totalpacket": "99"
    },
    "UC3": {
      "dropbytes": "41",
      "droppacket": "48",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "60"
    },
    "UC4": {
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "8"
    },
    "UC5": {
      "dropbytes": "92",
      "droppacket": "75",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "15",
      "totalpacket": "83"
    },
    "UC6": {
      "dropbytes": "71",
      "droppacket": "50",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "26",
      "totalpacket": "84"
    },
    "UC7": {
      "dropbytes": "80",
      "droppacket": "49",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "19",
      "totalpacket": "27"
    },
    "UC8": {
      "dropbytes": "33",
      "droppacket": "13",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "13"
    },
    "UC9": {
      "dropbytes": "31",
      "droppacket": "86",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "48",
      "totalpacket": "43"
    }
  },
  "Ethernet8": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "73",
      "droppacket": "76",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "81"
    },
    "MC11": {
      "dropbytes": "66",
      "droppacket": "29",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "16",
      "totalpacket": "29"
    },
    "MC12": {
      "dropbytes": "35",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "32"
    },
    "MC13": {
      "dropbytes": "93",
      "droppacket": "72",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "79"
    },
    "MC14": {
      "dropbytes": "50",
      "droppacket": "67",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "23"
    },
    "MC15": {
      "dropbytes": "14",
      "droppacket": "97",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "10",
      "totalpacket": "37"
    },
    "MC16": {
      "dropbytes": "43",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "30"
    },
    "MC17": {
      "dropbytes": "84",
      "droppacket": "54",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "0"
    },
    "MC18": {
      "dropbytes": "79",
      "droppacket": "24",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "69"
    },
    "MC19": {
      "dropbytes": "3",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "20"
    },
    "UC1": {
      "dropbytes": "91",
      "droppacket": "68",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "38"
    },
    "UC2": {
      "dropbytes": "51",
      "droppacket": "79",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "65",
      "totalpacket": "16"
    },
    "UC3": {
      "dropbytes": "72",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "97",
      "totalpacket": "11"
    },
    "UC4": {
      "dropbytes": "62",
      "droppacket": "62",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "54"
    },
    "UC5": {
      "dropbytes": "59",
      "droppacket": "30",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "13"
    },
    "UC6": {
      "dropbytes": "85",
      "droppacket": "99",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "67",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "88",
      "droppacket": "38",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "2"
    },
    "UC8": {
      "dropbytes": "43",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "82",
      "totalpacket": "0"
    },
    "UC9": {
      "dropbytes": "61",
      "droppacket": "91",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "80"
    }
  }
}"""


show_queue_counters_port_json = """\
{
  "Ethernet8": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "73",
      "droppacket": "76",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "81"
    },
    "MC11": {
      "dropbytes": "66",
      "droppacket": "29",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "16",
      "totalpacket": "29"
    },
    "MC12": {
      "dropbytes": "35",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "32"
    },
    "MC13": {
      "dropbytes": "93",
      "droppacket": "72",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "79"
    },
    "MC14": {
      "dropbytes": "50",
      "droppacket": "67",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "23"
    },
    "MC15": {
      "dropbytes": "14",
      "droppacket": "97",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "10",
      "totalpacket": "37"
    },
    "MC16": {
      "dropbytes": "43",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "30"
    },
    "MC17": {
      "dropbytes": "84",
      "droppacket": "54",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "0"
    },
    "MC18": {
      "dropbytes": "79",
      "droppacket": "24",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "69"
    },
    "MC19": {
      "dropbytes": "3",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "20"
    },
    "UC0": {
      "dropbytes": "0",
      "droppacket": "0",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "0",
      "totalpacket": "0"
    },
    "UC1": {
      "dropbytes": "91",
      "droppacket": "68",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "38"
    },
    "UC2": {
      "dropbytes": "51",
      "droppacket": "79",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "65",
      "totalpacket": "16"
    },
    "UC3": {
      "dropbytes": "72",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "97",
      "totalpacket": "11"
    },
    "UC4": {
      "dropbytes": "62",
      "droppacket": "62",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "54"
    },
    "UC5": {
      "dropbytes": "59",
      "droppacket": "30",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "13"
    },
    "UC6": {
      "dropbytes": "85",
      "droppacket": "99",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "67",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "88",
      "droppacket": "38",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "2"
    },
    "UC8": {
      "dropbytes": "43",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "82",
      "totalpacket": "0"
    },
    "UC9": {
      "dropbytes": "61",
      "droppacket": "91",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "80"
    }
  }
}"""


show_queue_counters_port_json_nz = """\
{
  "Ethernet8": {
    "ALL20": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL21": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL22": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL23": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL24": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL25": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL26": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL27": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL28": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "ALL29": {
      "dropbytes": "N/A",
      "droppacket": "N/A",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "N/A",
      "totalpacket": "N/A"
    },
    "MC10": {
      "dropbytes": "73",
      "droppacket": "76",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "81"
    },
    "MC11": {
      "dropbytes": "66",
      "droppacket": "29",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "16",
      "totalpacket": "29"
    },
    "MC12": {
      "dropbytes": "35",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "32"
    },
    "MC13": {
      "dropbytes": "93",
      "droppacket": "72",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "79"
    },
    "MC14": {
      "dropbytes": "50",
      "droppacket": "67",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "23"
    },
    "MC15": {
      "dropbytes": "14",
      "droppacket": "97",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "10",
      "totalpacket": "37"
    },
    "MC16": {
      "dropbytes": "43",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "30"
    },
    "MC17": {
      "dropbytes": "84",
      "droppacket": "54",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "0"
    },
    "MC18": {
      "dropbytes": "79",
      "droppacket": "24",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "69"
    },
    "MC19": {
      "dropbytes": "3",
      "droppacket": "84",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "12",
      "totalpacket": "20"
    },
    "UC1": {
      "dropbytes": "91",
      "droppacket": "68",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "38"
    },
    "UC2": {
      "dropbytes": "51",
      "droppacket": "79",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "65",
      "totalpacket": "16"
    },
    "UC3": {
      "dropbytes": "72",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "97",
      "totalpacket": "11"
    },
    "UC4": {
      "dropbytes": "62",
      "droppacket": "62",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "89",
      "totalpacket": "54"
    },
    "UC5": {
      "dropbytes": "59",
      "droppacket": "30",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "13"
    },
    "UC6": {
      "dropbytes": "85",
      "droppacket": "99",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "67",
      "totalpacket": "49"
    },
    "UC7": {
      "dropbytes": "88",
      "droppacket": "38",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "63",
      "totalpacket": "2"
    },
    "UC8": {
      "dropbytes": "43",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "82",
      "totalpacket": "0"
    },
    "UC9": {
      "dropbytes": "61",
      "droppacket": "91",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "80"
    }
  }
}"""


show_queue_voq_counters = """\
For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet0   VOQ0               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ1              60               43           39             1                     1       N/A        N/A       N/A
testsw|Ethernet0   VOQ2              82                7           39            21                    19       N/A        N/A       N/A
testsw|Ethernet0   VOQ3              11               59           12            94                    12       N/A        N/A       N/A
testsw|Ethernet0   VOQ4              36               62           35            40                    11       N/A        N/A       N/A
testsw|Ethernet0   VOQ5              49               91            2            88                    15       N/A        N/A       N/A
testsw|Ethernet0   VOQ6              33               17           94            74                    17       N/A        N/A       N/A
testsw|Ethernet0   VOQ7              40               71           95            33                    73       N/A        N/A       N/A

For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet4   VOQ0              54                8           93            78                    29       N/A        N/A       N/A
testsw|Ethernet4   VOQ1              83               96           74             9                    42       N/A        N/A       N/A
testsw|Ethernet4   VOQ2              15               60           61            31                    54       N/A        N/A       N/A
testsw|Ethernet4   VOQ3              45               52           82            94                    19       N/A        N/A       N/A
testsw|Ethernet4   VOQ4              55               88           89            52                    28       N/A        N/A       N/A
testsw|Ethernet4   VOQ5              14               70           95            79                    13       N/A        N/A       N/A
testsw|Ethernet4   VOQ6              68               60           66            81                    22       N/A        N/A       N/A
testsw|Ethernet4   VOQ7              63                4           48            76                    53       N/A        N/A       N/A

For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet8   VOQ0              41               73           77            74                    67       N/A        N/A       N/A
testsw|Ethernet8   VOQ1              60               21           56            54                    79       N/A        N/A       N/A
testsw|Ethernet8   VOQ2              57               31           12            39                    35       N/A        N/A       N/A
testsw|Ethernet8   VOQ3              41               96           70            98                    47       N/A        N/A       N/A
testsw|Ethernet8   VOQ4              18               49           63            36                    62       N/A        N/A       N/A
testsw|Ethernet8   VOQ5              99               90            3            15                    19       N/A        N/A       N/A
testsw|Ethernet8   VOQ6               8               84           82            94                    33       N/A        N/A       N/A
testsw|Ethernet8   VOQ7              83               15           75            92                     3       N/A        N/A       N/A

"""

show_queue_voq_counters_nz = """\
For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet0   VOQ1              60               43           39             1                     1       N/A        N/A       N/A
testsw|Ethernet0   VOQ2              82                7           39            21                    19       N/A        N/A       N/A
testsw|Ethernet0   VOQ3              11               59           12            94                    12       N/A        N/A       N/A
testsw|Ethernet0   VOQ4              36               62           35            40                    11       N/A        N/A       N/A
testsw|Ethernet0   VOQ5              49               91            2            88                    15       N/A        N/A       N/A
testsw|Ethernet0   VOQ6              33               17           94            74                    17       N/A        N/A       N/A
testsw|Ethernet0   VOQ7              40               71           95            33                    73       N/A        N/A       N/A

For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet4   VOQ0              54                8           93            78                    29       N/A        N/A       N/A
testsw|Ethernet4   VOQ1              83               96           74             9                    42       N/A        N/A       N/A
testsw|Ethernet4   VOQ2              15               60           61            31                    54       N/A        N/A       N/A
testsw|Ethernet4   VOQ3              45               52           82            94                    19       N/A        N/A       N/A
testsw|Ethernet4   VOQ4              55               88           89            52                    28       N/A        N/A       N/A
testsw|Ethernet4   VOQ5              14               70           95            79                    13       N/A        N/A       N/A
testsw|Ethernet4   VOQ6              68               60           66            81                    22       N/A        N/A       N/A
testsw|Ethernet4   VOQ7              63                4           48            76                    53       N/A        N/A       N/A

For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet8   VOQ0              41               73           77            74                    67       N/A        N/A       N/A
testsw|Ethernet8   VOQ1              60               21           56            54                    79       N/A        N/A       N/A
testsw|Ethernet8   VOQ2              57               31           12            39                    35       N/A        N/A       N/A
testsw|Ethernet8   VOQ3              41               96           70            98                    47       N/A        N/A       N/A
testsw|Ethernet8   VOQ4              18               49           63            36                    62       N/A        N/A       N/A
testsw|Ethernet8   VOQ5              99               90            3            15                    19       N/A        N/A       N/A
testsw|Ethernet8   VOQ6               8               84           82            94                    33       N/A        N/A       N/A
testsw|Ethernet8   VOQ7              83               15           75            92                     3       N/A        N/A       N/A

"""

show_queue_voq_counters_with_clear = ["""\
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet0   VOQ0               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ1               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ2               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ3               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ4               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ5               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ6               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ7               0                0            0             0                     0       N/A        N/A       N/A
""", """\
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet4   VOQ0               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ1               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ2               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ3               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ4               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ5               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ6               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet4   VOQ7               0                0            0             0                     0       N/A        N/A       N/A
""", """\
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet8   VOQ0               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ1               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ2               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ3               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ4               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ5               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ6               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet8   VOQ7               0                0            0             0                     0       N/A        N/A       N/A
"""
]

show_queue_port_voq_counters = """\
For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet0   VOQ0               0                0            0             0                     0       N/A        N/A       N/A
testsw|Ethernet0   VOQ1              60               43           39             1                     1       N/A        N/A       N/A
testsw|Ethernet0   VOQ2              82                7           39            21                    19       N/A        N/A       N/A
testsw|Ethernet0   VOQ3              11               59           12            94                    12       N/A        N/A       N/A
testsw|Ethernet0   VOQ4              36               62           35            40                    11       N/A        N/A       N/A
testsw|Ethernet0   VOQ5              49               91            2            88                    15       N/A        N/A       N/A
testsw|Ethernet0   VOQ6              33               17           94            74                    17       N/A        N/A       N/A
testsw|Ethernet0   VOQ7              40               71           95            33                    73       N/A        N/A       N/A

"""

show_queue_port_voq_counters_nz = """\
For namespace :
            Port    Voq    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes    Credit-WD-Del/pkts    Pkts/s    Bytes/s    Bits/s
----------------  -----  --------------  ---------------  -----------  ------------  --------------------  --------  ---------  --------
testsw|Ethernet0   VOQ1              60               43           39             1                     1       N/A        N/A       N/A
testsw|Ethernet0   VOQ2              82                7           39            21                    19       N/A        N/A       N/A
testsw|Ethernet0   VOQ3              11               59           12            94                    12       N/A        N/A       N/A
testsw|Ethernet0   VOQ4              36               62           35            40                    11       N/A        N/A       N/A
testsw|Ethernet0   VOQ5              49               91            2            88                    15       N/A        N/A       N/A
testsw|Ethernet0   VOQ6              33               17           94            74                    17       N/A        N/A       N/A
testsw|Ethernet0   VOQ7              40               71           95            33                    73       N/A        N/A       N/A

"""

show_queue_voq_counters_json = """\
{
  "testsw|Ethernet0": {
    "VOQ0": {
      "creditWDPkts": "0",
      "dropbytes": "0",
      "droppacket": "0",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "0",
      "totalpacket": "0"
    },
    "VOQ1": {
      "creditWDPkts": "1",
      "dropbytes": "1",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "43",
      "totalpacket": "60"
    },
    "VOQ2": {
      "creditWDPkts": "19",
      "dropbytes": "21",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "82"
    },
    "VOQ3": {
      "creditWDPkts": "12",
      "dropbytes": "94",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "11"
    },
    "VOQ4": {
      "creditWDPkts": "11",
      "dropbytes": "40",
      "droppacket": "35",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "62",
      "totalpacket": "36"
    },
    "VOQ5": {
      "creditWDPkts": "15",
      "dropbytes": "88",
      "droppacket": "2",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "91",
      "totalpacket": "49"
    },
    "VOQ6": {
      "creditWDPkts": "17",
      "dropbytes": "74",
      "droppacket": "94",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "33"
    },
    "VOQ7": {
      "creditWDPkts": "73",
      "dropbytes": "33",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "71",
      "totalpacket": "40"
    }
  },
  "testsw|Ethernet4": {
    "VOQ0": {
      "creditWDPkts": "29",
      "dropbytes": "78",
      "droppacket": "93",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "8",
      "totalpacket": "54"
    },
    "VOQ1": {
      "creditWDPkts": "42",
      "dropbytes": "9",
      "droppacket": "74",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "83"
    },
    "VOQ2": {
      "creditWDPkts": "54",
      "dropbytes": "31",
      "droppacket": "61",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "15"
    },
    "VOQ3": {
      "creditWDPkts": "19",
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "52",
      "totalpacket": "45"
    },
    "VOQ4": {
      "creditWDPkts": "28",
      "dropbytes": "52",
      "droppacket": "89",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "88",
      "totalpacket": "55"
    },
    "VOQ5": {
      "creditWDPkts": "13",
      "dropbytes": "79",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "70",
      "totalpacket": "14"
    },
    "VOQ6": {
      "creditWDPkts": "22",
      "dropbytes": "81",
      "droppacket": "66",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "60",
      "totalpacket": "68"
    },
    "VOQ7": {
      "creditWDPkts": "53",
      "dropbytes": "76",
      "droppacket": "48",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "4",
      "totalpacket": "63"
    }
  },
  "testsw|Ethernet8": {
    "VOQ0": {
      "creditWDPkts": "67",
      "dropbytes": "74",
      "droppacket": "77",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "73",
      "totalpacket": "41"
    },
    "VOQ1": {
      "creditWDPkts": "79",
      "dropbytes": "54",
      "droppacket": "56",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "21",
      "totalpacket": "60"
    },
    "VOQ2": {
      "creditWDPkts": "35",
      "dropbytes": "39",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "31",
      "totalpacket": "57"
    },
    "VOQ3": {
      "creditWDPkts": "47",
      "dropbytes": "98",
      "droppacket": "70",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "96",
      "totalpacket": "41"
    },
    "VOQ4": {
      "creditWDPkts": "62",
      "dropbytes": "36",
      "droppacket": "63",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "49",
      "totalpacket": "18"
    },
    "VOQ5": {
      "creditWDPkts": "19",
      "dropbytes": "15",
      "droppacket": "3",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "90",
      "totalpacket": "99"
    },
    "VOQ6": {
      "creditWDPkts": "33",
      "dropbytes": "94",
      "droppacket": "82",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "84",
      "totalpacket": "8"
    },
    "VOQ7": {
      "creditWDPkts": "3",
      "dropbytes": "92",
      "droppacket": "75",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "15",
      "totalpacket": "83"
    }
  }
}"""

show_queue_port_voq_counters_json = """\
{
  "testsw|Ethernet0": {
    "VOQ0": {
      "creditWDPkts": "0",
      "dropbytes": "0",
      "droppacket": "0",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "0",
      "totalpacket": "0"
    },
    "VOQ1": {
      "creditWDPkts": "1",
      "dropbytes": "1",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "43",
      "totalpacket": "60"
    },
    "VOQ2": {
      "creditWDPkts": "19",
      "dropbytes": "21",
      "droppacket": "39",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "7",
      "totalpacket": "82"
    },
    "VOQ3": {
      "creditWDPkts": "12",
      "dropbytes": "94",
      "droppacket": "12",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "59",
      "totalpacket": "11"
    },
    "VOQ4": {
      "creditWDPkts": "11",
      "dropbytes": "40",
      "droppacket": "35",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "62",
      "totalpacket": "36"
    },
    "VOQ5": {
      "creditWDPkts": "15",
      "dropbytes": "88",
      "droppacket": "2",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "91",
      "totalpacket": "49"
    },
    "VOQ6": {
      "creditWDPkts": "17",
      "dropbytes": "74",
      "droppacket": "94",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "17",
      "totalpacket": "33"
    },
    "VOQ7": {
      "creditWDPkts": "73",
      "dropbytes": "33",
      "droppacket": "95",
      "qbitsps": "N/A",
      "qbytesps": "N/A",
      "qpktsps": "N/A",
      "totalbytes": "71",
      "totalpacket": "40"
    }
  }
}"""

class TestQueue(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING_IS_SUP'] = "0"
        print("SETUP")

    def test_queue_counters(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            []
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_counters

    def test_queue_counters_nonzero(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--nonzero"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_counters_nz

    def test_queue_counters_with_clear(self):
        runner = CliRunner()
        result = runner.invoke(clear.cli.commands['queuecounters'], [])
        assert result.exit_code == 0
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            []
        )
        print(result.output)
        show.run_command(['queuestat', '-d'])
        assert result.exit_code == 0
        assert "Ethernet0 Last cached time was" in result.output and \
                "Ethernet4 Last cached time was" in result.output and \
                "Ethernet8 Last cached time was" in result.output
        assert show_queue_counters_with_clear[0] in result.output and \
                show_queue_counters_with_clear[1] in result.output and \
                show_queue_counters_with_clear[2] in result.output

    def test_queue_counters_port(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["Ethernet8"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_counters_port

    def test_queue_counters_port_nz(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["Ethernet8", "--nonzero"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_counters_port_nz

    def test_queue_counters_json(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--json"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        assert json_dump(json_output) == show_queue_counters_json

    def test_queue_counters_json_nz(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--json", "--nonzero"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        assert json_dump(json_output) == show_queue_counters_json_nz

    def test_queue_counters_port_json(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["Ethernet8", "--json"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        assert json_dump(json_output) == show_queue_counters_port_json

    def test_queue_counters_port_json_nz(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["Ethernet8", "--json", "--nonzero"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        assert json_dump(json_output) == show_queue_counters_port_json_nz

    def test_queue_voq_counters(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--voq"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_voq_counters

    def test_queue_voq_counters_nz(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--voq", "--nonzero"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_voq_counters_nz

    def test_queue_voq_counters_with_clear(self):
        runner = CliRunner()
        result = runner.invoke(clear.cli.commands['queuecounters'], [])
        assert result.exit_code == 0
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--voq"]
        )
        print(result.output)
        show.run_command(['queuestat', '-d', '--voq'])
        assert result.exit_code == 0
        assert "Ethernet0 Last cached time was" in result.output and \
                "Ethernet4 Last cached time was" in result.output and \
                "Ethernet8 Last cached time was" in result.output
        assert show_queue_voq_counters_with_clear[0] in result.output and \
                show_queue_voq_counters_with_clear[1] in result.output and \
                show_queue_voq_counters_with_clear[2] in result.output

    def test_queue_port_voq_counters(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["testsw|Ethernet0", "--voq"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_port_voq_counters

    def test_queue_port_voq_counters_nz(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["testsw|Ethernet0", "--voq", "--nonzero"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_queue_port_voq_counters_nz

    def test_queue_voq_counters_json(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["--voq", "--json"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        print(json_dump(json_output))
        print(show_queue_voq_counters_json)
        assert json_dump(json_output) == show_queue_voq_counters_json

    def test_queue_voq_counters_port_json(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["queue"].commands["counters"],
            ["testsw|Ethernet0", "--voq", "--json"]
        )
        assert result.exit_code == 0
        print(result.output)
        json_output = json.loads(result.output)

        # remove "time" from the output
        for _, v in json_output.items():
            del v["time"]
        assert json_dump(json_output) == show_queue_port_voq_counters_json

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
