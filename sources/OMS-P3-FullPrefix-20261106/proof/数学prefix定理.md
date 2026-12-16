# 機械確認済みFO包みから有限prefixへ

本書は外部数学証明であり、Tamarinでのprefix_all_earlier／prefix_order_exactの閉鎖証明でも、新たな機械refinementでもない。

## 前提と機械境界

対象は旧Eq規則を完全保持したlinked／succそれぞれの許容有限トレース。鍵pごとにIssued、Installedを時刻順の列とする。各規則はそれぞれのactionを1個のみ生成する。同時刻の成分一致もone_issued_per_time、one_installed_per_timeで機械確認した。全補題の順序・式・SHAはsuccessのモデルとexpected.json。発行側限定5補題はruns/02-linked-issuer、04-succ-issuerでsourcesもInstalled補題もなしに閉鎖。全体はruns/09-linked-clean、10-succ-cleanで17/17閉鎖、sorryなし。

F1=issued_unique、F2=issued_nonzero、F3=issued_outgoing_unique、F4=issued_predecessor、F5=issued_edge_order。A=authenticated_predecessor、P=installed_predecessor、U=no_reinstall。

## 発行側Cの導出

任意発行辺の始点がzeroでなければF4で先行する入辺が存在する。時刻が厳密に減るため有限トレースでは逆向き探索はzero始点で終わる。F3および同時刻成分一致よりzeroからの各段の出辺は唯一であり、すべての発行辺は1本の鎖に属する。F5で鎖の接続順と発行時刻順は一致する。F1により異なる辺の終点は相異なり、F2によりいずれもzeroでない。したがって発行列は

e_r=(p,x_{r-1},x_r,c_r), r=1,...,m, x_0=zero

となり、全x_0,...,x_mは相異なる。このCの導出は受理側A/P/Uもprefixも使わない。

## C+A+P+Uから完全prefix

受理列の長さkについて帰納する。0件は空prefix。先頭r件がe_1,...,e_rだとし、次の受理をfとする。Aより全成分一致の既発行辺e_qがあり、その発行時刻はfより前。Pよりfの始点はzero、または先行受理の終点x_h（1≦h≦r）。zeroの場合h=0と置く。Cの頂点相異性よりq=h+1なのでq≦r+1。もしq≦rなら第q受理と今回の受理が同じ終点x_qを持ち、Uで時刻が同一となるが異なる受理位置なので矛盾。ゆえにq=r+1。従って全受理列は発行列の先頭k辺に内容cを含め完全一致し、対応する発行はそれぞれ先行する。

逆にこの完全prefix性があれば、Aは先行発行条件、Pは直前受理またはzero開始、UはCの終点相異性から得る。よって有限・整形式・Cの下で完全prefixとA∧P∧Uは同値。

## 未閉鎖の2式の数学的帰結

prefix_all_earlier：受理f=e_qに対応する発行より早い発行e_tはt<q。prefixにより第t受理が存在し、その受理時刻は第q受理より前。内容も全成分一致する。

prefix_order_exact：2受理の位置r,sに対応する発行はe_r,e_s。同じ列の位置の厳密順序はそれぞれの時刻の厳密順序に等しいので、受理時刻i<j iff 発行時刻u<v。同じ辺の場合は両方とも偽で整合する。

これらは数学的帰結であり、新規の機械閉鎖とは記さない。入力任意c、未発行／未受理、未受理suffix、遅延／再送を排除しない。クラッシュ、reset、フォーク、鍵漏洩、実装適合性、freshとsuccの全項双模倣は対象外。

## 依存の注意

sources2件は全体モデルの各同一実行でともに選択し閉鎖した。sources単独選択が相互非依存を保証するとは扱わない。dependencies.jsonは利用可能な先行reuseとsources群の保守的包みであり、動的最小依存グラフではない。未完の全被覆／順序補題にはreuseがなく、配布成功モデルから除去した。旧13補題の順序を変更していない。
