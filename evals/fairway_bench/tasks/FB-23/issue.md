# Sanctions list names rejected because of capitalisation

Since we restricted `list_name` to the four known lists, the screening feed's
import fails: it sends `ofac sdn` and `Uk Ofsi`. These are clearly the right
lists.

Please accept the known list names regardless of case and extra whitespace, and
store/return the canonical spelling (`OFAC SDN`, `EU`, `UK OFSI`, `UN`). Unknown
names are still a 422.
